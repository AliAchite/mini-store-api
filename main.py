from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm,OAuth2PasswordBearer
from typing import List, Optional
from database import init_db
from models import ProductCreate, ProductResponse,ProductUpdate,OrderCreate,OrderResponse,UserCreate,UserResponse,TokenResponse
import crud
import auth
import jwt
app = FastAPI(title="Mini Store API")

@app.on_event("startup")
def startup_event():
    init_db()

@app.post("/auth/login", response_model=TokenResponse)
def login(form_data: OAuth2PasswordRequestForm = Depends()):#نموذج جاهز في FastAPI و OAuth2 يجعل صفحة /docs توفر لك زر Authorize وتعرض نموذج تسجيل دخول جاهز للتجربة فوراً.
    user = crud.authenticate_user(email=form_data.username,password=form_data.password,)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="البريد الإلكتروني أو كلمة المرور غير صحيحة",headers={"WWW-Authenticate": "Bearer"},)
    access_token = auth.create_access_token(user_id=user["id"])
    return {"access_token": access_token,"token_type": "bearer",}

#  إضافة منتج جديد
@app.post("/products", response_model=ProductResponse)
def Createproduct(product: ProductCreate):
    return crud.create_product(product)

# عرض كل المنتجات 
@app.get("/products", response_model=List[ProductResponse])
def Getproducts(search: Optional[str] = None):
    return crud.get_products(search)

#  جلب منتج واحد حسب الـ ID
@app.get("/products/{product_id}", response_model=ProductResponse)
def Getproduct(product_id: int):
    return crud.get_product(product_id)

#  تعديل منتج 
@app.put("/products/{product_id}", response_model=ProductResponse)
def Updateproduct(product_id: int, product_update: ProductUpdate):
    updated=crud.update_product(product_id,product_update)
    if updated == None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"المنتج برقم {product_id} غير موجود")
    return updated

#  حذف منتج
@app.delete("/products/{product_id}", status_code=status.HTTP_200_OK)
def Deleteproduct(product_id: int):
    deleted =crud.delete_product(product_id)
    if deleted ==None:
        raise HTTPException(  status_code=status.HTTP_404_NOT_FOUND, detail=f"المنتج برقم {product_id} غير موجود"   )
    return deleted
#--------------------oredr------------------
#  إنشاء طلب
@app.post("/orders", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(order: OrderCreate):
    task = crud.CreateOrder(order)
    if task ==("user not found"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail=f"المستخدم برقم {order.user_id} غير موجود",)
    if task ==None: 
        raise HTTPException(  status_code=status.HTTP_404_NOT_FOUND, detail=f"المنتج برقم {order.product_id} غير موجود"   )
    if task ==("empty"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="الكميه غير كافيه في المخزون")
    return task

# جلب جميع الطلبات  
@app.get("/orders", response_model=List[OrderResponse])
def GetOrder():
    return crud.get_orders()
# جلب الطلب  
@app.get("/orders/{order_id}",response_model=OrderResponse)
def GetOrder_pyid(order_id: int):
    order= crud.get_order(order_id)
    if order ==None:
        raise HTTPException( status_code=status.HTTP_404_NOT_FOUND, detail=f"الطلب برقم {order_id} غير موجود")
    return order
# إلغاء طلب وإرجاع الكمية إلى المخزون
@app.delete("/orders/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
def DeleteOreder(order_id: int):
    delete= crud.delete_order(order_id)
    if delete==None:
        raise HTTPException( status_code=status.HTTP_404_NOT_FOUND, detail=f"الطلب برقم {order_id} غير موجود")
    return delete
#-----------------------------users--------------------
# إنشاء مستخدم جديد
@app.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def CreateUser(user: UserCreate):
    return crud.create_user(user)

# جلب جميع المستخدمين
@app.get("/users", response_model=List[UserResponse])
def GetUsers():
    return crud.get_users()



