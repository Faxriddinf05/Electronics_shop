from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from database import get_db
from models.cart import CartItem
from models.product import Product
from routers.auth import get_current_user
from fastapi.templating import Jinja2Templates

templates = Jinja2Templates(directory="templates")

router = APIRouter(prefix="/cart", tags=["cart"])


@router.get("/")
def view_cart(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    items = db.query(CartItem).filter(CartItem.user_id == user.id).all()
    total = sum(item.product.price * item.quantity for item in items)
    return templates.TemplateResponse(request, "cart.html", {"items": items, "total": total, "user": user})


@router.post("/add")
async def add_to_cart(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    form = await request.form()
    product_id = int(form.get("product_id"))
    quantity = int(form.get("quantity", 1))

    existing = db.query(CartItem).filter(
        CartItem.user_id == user.id,
        CartItem.product_id == product_id
    ).first()

    if existing:
        existing.quantity += quantity
    else:
        cart_item = CartItem(user_id=user.id, product_id=product_id, quantity=quantity)
        db.add(cart_item)

    db.commit()
    return RedirectResponse(url="/cart/", status_code=302)


@router.post("/remove/{item_id}")
def remove_from_cart(item_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    item = db.query(CartItem).filter(CartItem.id == item_id, CartItem.user_id == user.id).first()
    if item:
        db.delete(item)
        db.commit()
    return RedirectResponse(url="/cart/", status_code=302)