from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm,OAuth2PasswordBearer
from typing import List, Optional
from database import init_db
from models import ProductCreate, ProductResponse,ProductUpdate,OrderCreate,OrderResponse,UserCreate,UserResponse,TokenResponse
import crud
import auth
app = FastAPI(title="Mini Store API")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
@app.on_event("startup")
def startup_event():
    init_db()
# التحقق من التوكن انه سليم وما انتهت صلاحيته
def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    credentials_exception = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="التوكن غير صالح أو منتهي الصلاحية",headers={"WWW-Authenticate": "Bearer"},)
    try:
        payload = auth.decode_access_token(token)
        sub = payload.get("sub")
        if sub is None:
            raise credentials_exception
        user_id = int(sub)
    except Exception:
        raise credentials_exception
    user = crud.get_user_by_id(user_id)
    if user is None:
        raise credentials_exception
    return user
#حمايه للادمن 
def require_admin(current_user: dict = Depends(get_current_user)):
    if current_user.get("role", "").upper() != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="Admin access required",)
    return current_user

#اعطاء التوكن 
@app.post("/auth/login", response_model=TokenResponse)
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = crud.authenticate_user(form_data.username, form_data.password)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="البريد الإلكتروني أو كلمة المرور غير صحيحة",headers={"WWW-Authenticate": "Bearer"},)
    token = auth.create_access_token(user["id"])
    return {"access_token": token, "token_type": "bearer"}


#-----------------------------------------------------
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
def create_order(order: OrderCreate,current_user: dict = Depends(get_current_user)):
    task = crud.CreateOrder(order, current_user["id"])
    if task ==("user not found"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail=f"المستخدم برقم {order.user_id} غير موجود",)
    if task ==None: 
        raise HTTPException(  status_code=status.HTTP_404_NOT_FOUND, detail=f"المنتج برقم {order.product_id} غير موجود"   )
    if task ==("empty"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="الكميه غير كافيه في المخزون")
    return task

# جلب جميع الطلبات  
@app.get("/admin/orders", response_model=List[OrderResponse])
def GetOrder(admin: dict = Depends(require_admin)):
    return crud.get_orders()

#جلب جميع الطلبات من ال user
@app.get("/orders/me")
def get_my_orders(current_user: dict = Depends(get_current_user)):
    return crud.get_orders_by_user(current_user["id"])
# جلب الطلب  
@app.get("/orders/{order_id}",response_model=OrderResponse)
def GetOrder_pyid(order_id: int,current_user: dict = Depends(get_current_user)):
    order= crud.get_order(order_id)
    if order ==None:
        raise HTTPException( status_code=status.HTTP_404_NOT_FOUND, detail=f"الطلب برقم {order_id} غير موجود")
    if order["user_id"] != current_user["id"]:
      raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="Not authorized to cancel this order",)
    return order
# إلغاء طلب وإرجاع الكمية إلى المخزون
@app.delete("/orders/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
def DeleteOreder(order_id: int,current_user: dict = Depends(get_current_user)):
    order = crud.get_order(order_id)
    if order ==None:
        raise HTTPException( status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    if order["user_id"] != current_user["id"]:
      raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="Not authorized to cancel this order",)
    delete= crud.delete_order(order_id)
    return delete
#-----------------------------users--------------------
# إنشاء مستخدم جديد
@app.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def CreateUser(user: UserCreate):
    return crud.create_user(user)

# جلب جميع المستخدمين
@app.get("/admin/users", response_model=List[UserResponse])
def GetUsers(admin: dict = Depends(require_admin)):
    return crud.get_users()
