from fastapi import FastAPI, HTTPException, status
from typing import List, Optional
from database import get_db_connection, init_db
from models import ProductCreate, ProductResponse,ProductUpdate,OrderCreate,OrderResponse,UserCreate,UserResponse
import sqlite3
app = FastAPI(title="Mini Store API")

@app.on_event("startup")
def startup_event():
    init_db()

#  إضافة منتج جديد
@app.post("/products", response_model=ProductResponse)
def create_product(product: ProductCreate):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute(
        """  INSERT INTO products (name, description, price, stock) VALUES (?, ?, ?, ?)   """, (product.name, product.description, product.price, product.stock) )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return {
        "id": new_id,
        "name": product.name,
        "description": product.description,
        "price": product.price,
        "stock": product.stock
    }

# عرض كل المنتجات 
@app.get("/products", response_model=List[ProductResponse])
def get_products(search: Optional[str] = None):
    conn = get_db_connection()
    cursor = conn.cursor()
    if search:
        cursor.execute("SELECT * FROM products WHERE name LIKE ?", (f"%{search}%",))
    else:
        cursor.execute("SELECT * FROM products")

    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

#  جلب منتج واحد حسب الـ ID
@app.get("/products/{product_id}", response_model=ProductResponse)
def get_product(product_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()
    conn.close()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"المنتج برقم {product_id} غير موجود")
    return dict(row)

#  تعديل منتج 
@app.put("/products/{product_id}", response_model=ProductResponse)
def update_product(product_id: int, product_update: ProductUpdate):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    existing = cursor.fetchone()
    if existing is None:
        conn.close()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"المنتج برقم {product_id} غير موجود")
    
    updates = product_update.model_dump(exclude_unset=True)
    
    if updates:
        set_clause = ", ".join([f"{field} = ?" for field in updates.keys()])
        values = list(updates.values()) + [product_id]
        
        cursor.execute( f"UPDATE products SET {set_clause} WHERE id = ?",values )
        conn.commit()

    cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    updated_row = cursor.fetchone()
    conn.close()
    return dict(updated_row)

#  حذف منتج
@app.delete("/products/{product_id}", status_code=status.HTTP_200_OK)
def delete_product(product_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    existing = cursor.fetchone()
    if existing is None:
        conn.close()
        raise HTTPException(  status_code=status.HTTP_404_NOT_FOUND, detail=f"المنتج برقم {product_id} غير موجود"   )
          
    cursor.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()
    
    return {"message": f"تم حذف المنتج برقم {product_id} بنجاح"}

#  إنشاء طلب
@app.post("/orders", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(order: OrderCreate):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM products WHERE id = ?", (order.product_id,))
    product = cursor.fetchone()

    if product is None:
        conn.close()
        raise HTTPException( status_code=status.HTTP_404_NOT_FOUND,  detail=f"المنتج برقم {order.product_id} غير موجود")

    if product["stock"] < order.quantity:
        conn.close()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"الكمية غير كافية بالمخزون. المتوفر حالياً: {product['stock']}")

    total_price = product["price"] * order.quantity

    cursor.execute(""" INSERT INTO orders (product_id, quantity, total_price)   VALUES (?, ?, ?)  """, (order.product_id, order.quantity, total_price))
    new_order_id = cursor.lastrowid
    cursor.execute( """UPDATE products  SET stock = stock - ? WHERE id = ?""",(order.quantity, order.product_id))
    conn.commit()

    # جلب سجل الطلب الكامل 
    cursor.execute("SELECT * FROM orders WHERE id = ?", (new_order_id,))
    created_order = cursor.fetchone()
    conn.close()
    return dict(created_order)
# جلب جميع الطلبات  
@app.get("/orders", response_model=List[OrderResponse])
def get_orders():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]
# جلب الطلب 
@app.get("/orders/{order_id}",response_model=OrderResponse)
def get_order(order_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
    row = cursor.fetchone()
    conn.close()
    if row is None:
        raise HTTPException( status_code=status.HTTP_404_NOT_FOUND, detail=f"الطلب برقم {order_id} غير موجود")
    return dict(row)

# إلغاء طلب وإرجاع الكمية إلى المخزون
@app.delete("/orders/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_order(order_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
    order = cursor.fetchone()
    if order is None:
        conn.close()
        raise HTTPException( status_code=status.HTTP_404_NOT_FOUND, detail=f"الطلب برقم {order_id} غير موجود")
           
    cursor.execute(""" UPDATE products SET stock = stock + ? WHERE id = ?  """,(order["quantity"], order["product_id"]))
    cursor.execute("DELETE FROM orders WHERE id = ?", (order_id,))
    conn.commit()
    conn.close()

# إنشاء مستخدم جديد
@app.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(user: UserCreate):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        normalized_email = user.email.strip().lower()
        cursor.execute( """INSERT INTO users (name, email)VALUES (?, ?)  """,(user.name.strip(), normalized_email) )
        conn.commit()
        new_user_id = cursor.lastrowid
        cursor.execute("SELECT * FROM users WHERE id = ?", (new_user_id,))
        created_user = cursor.fetchone()
        return dict(created_user)
    except sqlite3.IntegrityError:
        raise HTTPException( status_code=status.HTTP_409_CONFLICT, detail="البريد الإلكتروني مستخدم مسبقاً")
    finally:
        conn.close()

# جلب جميع المستخدمين
@app.get("/users", response_model=List[UserResponse])
def get_users():
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users ORDER BY id DESC")
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


