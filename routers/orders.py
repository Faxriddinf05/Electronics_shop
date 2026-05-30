from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from database import get_db
from models.cart import CartItem
from models.order import Order, OrderItem
from routers.auth import get_current_user
from fastapi.templating import Jinja2Templates

templates = Jinja2Templates(directory="templates")

router = APIRouter(prefix="/orders", tags=["orders"])




@router.get("/checkout")
def checkout_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    items = db.query(CartItem).filter(CartItem.user_id == user.id).all()
    if not items:
        return RedirectResponse(url="/cart/", status_code=302)

    total = sum(item.product.price * item.quantity for item in items)
    return templates.TemplateResponse(request, "checkout.html", {"items": items, "total": total, "user": user})




@router.post("/checkout")
async def place_order(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    form = await request.form()
    address = form.get("address")

    items = db.query(CartItem).filter(CartItem.user_id == user.id).all()
    if not items:
        return RedirectResponse(url="/cart/", status_code=302)

    total = sum(item.product.price * item.quantity for item in items)

    order = Order(user_id=user.id, total=total, address=address, status="pending")
    db.add(order)
    db.flush()

    for item in items:
        order_item = OrderItem(
            order_id=order.id,
            product_id=item.product_id,
            quantity=item.quantity,
            price=item.product.price
        )
        db.add(order_item)
        db.delete(item)

    db.commit()
    return RedirectResponse(url="/orders/success", status_code=302)


@router.get("/success")
def order_success(request: Request):
    return templates.TemplateResponse(request, "success.html", {})



@router.get("/my")
def my_orders(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    orders = db.query(Order).filter(Order.user_id == user.id).order_by(Order.created_at.desc()).all()
    return templates.TemplateResponse(request, "my_orders.html", {"orders": orders, "user": user})



@router.get("/detail/{order_id}")
def order_detail(order_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    order = db.query(Order).filter(Order.id == order_id, Order.user_id == user.id).first()
    if not order:
        return RedirectResponse(url="/orders/my", status_code=302)

    return templates.TemplateResponse(request, "order_detail.html", {"order": order, "user": user})