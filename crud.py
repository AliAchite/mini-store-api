from fastapi import  HTTPException, status
from models import ProductCreate,ProductUpdate
from typing import  Optional
from database import get_db_connection
import sqlite3
from auth import hash_password, verify_password
#----------------product---------------
def create_product(product: ProductCreate):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:   
        cursor.execute("""INSERT INTO products (name, description, price, stock) VALUES (?, ?, ?, ?)   """, (product.name, product.description, product.price, product.stock) )
        conn.commit()
        new_id = cursor.lastrowid
        return {
            "id": new_id,
            "name": product.name,
            "description": product.description,
            "price": product.price,
            "stock": product.stock
        }
    finally:conn.close()

def get_products(search):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        if search:
            cursor.execute("SELECT * FROM products WHERE name LIKE ?", (f"%{search}%",))
        else:
            cursor.execute("SELECT * FROM products")
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    finally: conn.close()
   
def get_product(product_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        row = cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"المنتج برقم {product_id} غير موجود")
        return dict(row)
    finally:conn.close()

def update_product(product_id,product_update):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        existing = cursor.fetchone()
        if existing is None:
            return None
        updates = product_update.model_dump(exclude_unset=True)#تعرف شو اللي انبعت فعلاً مشان تحدّثه بالداتابيز، وتترك الباقي متل ما هو
        if updates:
            set_clause = ", ".join([f"{field} = ?" for field in updates.keys()])
            values = list(updates.values()) + [product_id]
            cursor.execute( f"UPDATE products SET {set_clause} WHERE id = ?",values )
            conn.commit()

        cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        updated_row = cursor.fetchone()
        return dict(updated_row)
    finally:conn.close()

def delete_product(product_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        existing = cursor.fetchone()
        if existing is None:
            return None
        cursor.execute("DELETE FROM products WHERE id = ?", (product_id,))
        conn.commit()
        return {"message": f"تم حذف المنتج برقم {product_id} بنجاح"}
    finally:conn.close()
    
#-----------------order--------------------
def CreateOrder(order,user_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id FROM users WHERE id = ?", (user_id,))
        if cursor.fetchone() is None:
            return ("user not found")
        cursor.execute("SELECT * FROM products WHERE id = ?", (order.product_id,))
        product = cursor.fetchone()
        if product is None:
           return None
        if product["stock"] < order.quantity:
            return ("empty")
            
        total_price = product["price"] * order.quantity
        cursor.execute(""" INSERT INTO orders (user_id,product_id, quantity, total_price)   VALUES (?,?, ?, ?)  """, (user_id,order.product_id, order.quantity, total_price))
        new_order_id = cursor.lastrowid
        cursor.execute( """UPDATE products  SET stock = stock - ? WHERE id = ?""",(order.quantity, order.product_id))
        conn.commit()
        # جلب سجل الطلب الكامل 
        cursor.execute("SELECT * FROM orders WHERE id = ?", (new_order_id,))
        created_order = cursor.fetchone()
        return dict(created_order)
    finally:conn.close()
def get_orders():     #هي للمستقبل مالازم تكون للمستخد العادي
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM orders ORDER BY id DESC")
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    finally:conn.close()

def get_order(order_id:int):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        row = cursor.fetchone()
        if row is None:
           return None
        return dict(row)
    finally:conn.close()

def delete_order(order_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        order = cursor.fetchone()
        cursor.execute(""" UPDATE products SET stock = stock + ? WHERE id = ?  """,(order["quantity"], order["product_id"]))
        cursor.execute("DELETE FROM orders WHERE id = ?", (order_id,))
        conn.commit()
    finally:conn.close()

def get_orders_by_user(user_id: int) -> list[dict]:
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC",(user_id,),  )
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()
#---------users------------------------
def create_user(user):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        hashed_pw = hash_password(user.password)
        cursor.execute( """INSERT INTO users (name, email,password_hash)VALUES (?, ?, ?)""",(user.name.strip(),user.email.strip().lower(),hashed_pw) )
        conn.commit()
        new_user_id = cursor.lastrowid
        cursor.execute("SELECT * FROM users WHERE id = ?", (new_user_id,))
        created_user = cursor.fetchone()
        return dict(created_user)
    except sqlite3.IntegrityError:
        raise HTTPException( status_code=status.HTTP_409_CONFLICT, detail="البريد الإلكتروني مستخدم مسبقاً")
    finally:
        conn.close()

def authenticate_user(email: str, password: str) -> Optional[dict]:
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        normalized_email = email.strip().lower()

        cursor.execute("SELECT * FROM users WHERE email = ?", (normalized_email,),)
        user_row = cursor.fetchone()
        if user_row is None:
            return None

        if not verify_password(password, user_row["password_hash"]):
            return None

        return dict(user_row)
    finally:
        conn.close()

def get_users():
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, email, created_at FROM users ORDER BY id DESC")
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()

def get_user_by_id(user_id: int):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id,role, name, email, created_at FROM users WHERE id = ?",(user_id,),)
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()



