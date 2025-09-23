from __future__ import annotations
from typing import List, Dict, Any, Optional
from uuid import uuid4
from enum import Enum
from hashlib import sha256

from fastapi import APIRouter, Depends, Request, HTTPException, status, Query, Path
from pydantic import BaseModel, Field

from ...dependencies import get_session, require_user_session, require_admin_session

router = APIRouter(prefix="", tags=["shop"])

class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    session_id: str
    username: str
    role: str

class CategoryDTO(BaseModel):
    id: str
    name: str

class ProductDTO(BaseModel):
    id: str
    name: str
    category_id: str
    price: int

class AddCategoryRequest(BaseModel):
    name: str
    id: Optional[str] = None

class UpdateCategoryRequest(BaseModel):
    name: str

class AddItemRequest(BaseModel):
    product_id: str
    quantity: int = Field(gt=0)

class CartItemDTO(BaseModel):
    product_id: str
    name: str
    unit_price: int
    quantity: int
    subtotal: int

class CartResponseDTO(BaseModel):
    items: List[CartItemDTO]
    total: int

class PaymentMethod(str, Enum):
    upi = "upi"
    debit_card = "debit_card"
    net_banking = "net_banking"
    paypal = "paypal"

class CheckoutRequest(BaseModel):
    payment_method: PaymentMethod

def _slugify(name: str) -> str:
    slug = "".join(ch.lower() if ch.isalnum() else "-" for ch in name).strip("-")
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug

@router.post("/login", response_model=LoginResponse)
def login(req: LoginRequest, request: Request) -> LoginResponse:
    users: Dict[str, Dict[str, Any]] = getattr(request.app.state, "demo_users", {})
    if req.username not in users:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    user = users[req.username]
    if sha256(req.password.encode("utf-8")).hexdigest() != user["password_hash"]:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    sid = str(uuid4())
    sessions: Dict[str, Dict[str, Any]] = getattr(request.app.state, "sessions", {})
    sessions[sid] = {"username": req.username, "role": user["role"]}
    request.app.state.sessions = sessions
    return LoginResponse(session_id=sid, username=req.username, role=user["role"])

@router.post("/logout")
def logout(request: Request, session: Dict[str, Any] = Depends(get_session)) -> Dict[str, Any]:
    sid = session["session_id"]
    sessions: Dict[str, Dict[str, Any]] = getattr(request.app.state, "sessions", {})
    if sid in sessions:
        del sessions[sid]
        request.app.state.sessions = sessions
    return {"message": "Logged out"}

@router.get("/catalog/categories", response_model=List[CategoryDTO])
def list_categories(request: Request) -> List[CategoryDTO]:
    categories: Dict[str, Dict[str, Any]] = getattr(request.app.state, "categories", {})
    return [CategoryDTO(**c) for c in categories.values()]

@router.get("/catalog/products", response_model=List[ProductDTO])
def list_products(request: Request, category_id: Optional[str] = Query(default=None)) -> List[ProductDTO]:
    products: Dict[str, Dict[str, Any]] = getattr(request.app.state, "products", {})
    if category_id:
        return [ProductDTO(**p) for p in products.values() if p.get("category_id") == category_id]
    return [ProductDTO(**p) for p in products.values()]

@router.get("/cart", response_model=CartResponseDTO)
def get_cart(
    request: Request,
    session: Dict[str, Any] = Depends(require_user_session),
) -> CartResponseDTO:
    carts: Dict[str, Dict[str, int]] = getattr(request.app.state, "carts", {})
    products: Dict[str, Dict[str, Any]] = getattr(request.app.state, "products", {})
    sid = session["session_id"]
    cart = carts.get(sid, {})
    items: List[CartItemDTO] = []
    total = 0
    for pid, qty in cart.items():
        prod = products.get(pid)
        if not prod:
            continue  # skip unknown products
        unit = int(prod["price"])
        subtotal = unit * int(qty)
        total += subtotal
        items.append(
            CartItemDTO(product_id=pid, name=prod["name"], unit_price=unit, quantity=int(qty), subtotal=subtotal)
        )
    return CartResponseDTO(items=items, total=total)

@router.post("/cart/items")
def add_cart_item(
    req: AddItemRequest,
    request: Request,
    session: Dict[str, Any] = Depends(require_user_session),
) -> Dict[str, Any]:
    products: Dict[str, Dict[str, Any]] = getattr(request.app.state, "products", {})
    if req.product_id not in products:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    carts: Dict[str, Dict[str, int]] = getattr(request.app.state, "carts", {})
    sid = session["session_id"]
    cart = carts.get(sid, {})
    cart[req.product_id] = int(cart.get(req.product_id, 0)) + int(req.quantity)
    carts[sid] = cart
    request.app.state.carts = carts
    return {"message": "Item added", "product_id": req.product_id, "quantity": cart[req.product_id]}

@router.delete("/cart/items/{product_id}")
def remove_cart_item(
    request: Request,
    product_id: str = Path(...),
    session: Dict[str, Any] = Depends(require_user_session),
) -> Dict[str, Any]:
    carts: Dict[str, Dict[str, int]] = getattr(request.app.state, "carts", {})
    sid = session["session_id"]
    cart = carts.get(sid, {})
    removed = False
    if product_id in cart:
        del cart[product_id]
        carts[sid] = cart
        request.app.state.carts = carts
        removed = True
    return {"removed": removed, "product_id": product_id}

@router.post("/checkout")
def checkout(
    req: CheckoutRequest,
    request: Request,
    session: Dict[str, Any] = Depends(require_user_session),
) -> Dict[str, Any]:
    carts: Dict[str, Dict[str, int]] = getattr(request.app.state, "carts", {})
    products: Dict[str, Dict[str, Any]] = getattr(request.app.state, "products", {})
    sid = session["session_id"]
    cart = carts.get(sid, {})
    # compute total
    total = 0
    for pid, qty in cart.items():
        prod = products.get(pid)
        if not prod:
            continue
        total += int(prod["price"]) * int(qty)
    if total <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cart is empty")

    method = req.payment_method
    if method == PaymentMethod.upi:
        msg = f"You will be shortly redirected to the portal for Unified Payment Interface to make a payment of Rs. {total}"
    elif method == PaymentMethod.net_banking:
        msg = f"You will be redirected to the Net Banking portal to make a payment of Rs. {total}"
    elif method == PaymentMethod.paypal:
        msg = f"You will be redirected to PayPal to complete a payment of Rs. {total}"
    elif method == PaymentMethod.debit_card:
        msg = f"Your order is successfully placed. Amount Rs. {total} will be charged to your debit card"
    else:
        msg = f"Your order is successfully placed for Rs. {total}"
    # Clear cart after checkout
    carts[sid] = {}
    request.app.state.carts = carts
    return {"message": msg, "total": total, "payment_method": method}

@router.post("/admin/categories", response_model=CategoryDTO)
def add_category(
    req: AddCategoryRequest,
    request: Request,
    session: Dict[str, Any] = Depends(require_admin_session),
) -> CategoryDTO:
    categories: Dict[str, Dict[str, Any]] = getattr(request.app.state, "categories", {})
    cid = req.id or _slugify(req.name)
    if cid in categories:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Category id already exists")
    categories[cid] = {"id": cid, "name": req.name}
    request.app.state.categories = categories
    return CategoryDTO(**categories[cid])

@router.patch("/admin/categories/{category_id}", response_model=CategoryDTO)
def update_category(
    req: UpdateCategoryRequest,
    request: Request,
    category_id: str = Path(...),
    session: Dict[str, Any] = Depends(require_admin_session),
) -> CategoryDTO:
    categories: Dict[str, Dict[str, Any]] = getattr(request.app.state, "categories", {})
    if category_id not in categories:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    categories[category_id]["name"] = req.name
    request.app.state.categories = categories
    return CategoryDTO(**categories[category_id])

@router.delete("/admin/categories/{category_id}")
def delete_category(
    request: Request,
    category_id: str = Path(...),
    session: Dict[str, Any] = Depends(require_admin_session),
) -> Dict[str, Any]:
    categories: Dict[str, Dict[str, Any]] = getattr(request.app.state, "categories", {})
    products: Dict[str, Dict[str, Any]] = getattr(request.app.state, "products", {})
    carts: Dict[str, Dict[str, int]] = getattr(request.app.state, "carts", {})
    if category_id not in categories:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    # remove category
    del categories[category_id]
    # cascade delete products in this category
    removed_products: List[str] = []
    for pid, p in list(products.items()):
        if p.get("category_id") == category_id:
            del products[pid]
            removed_products.append(pid)
    # purge removed products from all carts
    if removed_products:
        for sid, cart in carts.items():
            for pid in removed_products:
                cart.pop(pid, None)
        request.app.state.carts = carts
    request.app.state.categories = categories
    request.app.state.products = products
    return {"deleted": True, "category_id": category_id, "removed_products": removed_products}