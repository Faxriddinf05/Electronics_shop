from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from database import get_db
from models.product import Product
from models.order import Order
from models.user import User
from routers.auth import get_current_user
from fastapi.templating import Jinja2Templates
from typing import Optional

templates = Jinja2Templates(directory="templates")

router = APIRouter(prefix="/admin", tags=["admin"])


def require_admin(request: Request, db: Session):
    user = get_current_user(request, db)
    if not user or not user.is_admin:
        return None
    return user


@router.get("/")
def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    admin = require_admin(request, db)
    if not admin:
        return RedirectResponse(url="/auth/login", status_code=302)

    products = db.query(Product).all()
    orders = db.query(Order).all()
    users = db.query(User).all()

    # Stats
    total_revenue = sum(order.total for order in orders)
    pending_orders = len([o for o in orders if o.status == "pending"])
    delivered_orders = len([o for o in orders if o.status == "delivered"])
    recent_orders = db.query(Order).order_by(Order.created_at.desc()).limit(5).all()

    return templates.TemplateResponse(request, "admin/dashboard.html", {
        "products": products,
        "orders": orders,
        "users": users,
        "user": admin,
        "total_revenue": total_revenue,
        "pending_orders": pending_orders,
        "delivered_orders": delivered_orders,
        "recent_orders": recent_orders
    })


@router.get("/orders")
def admin_orders(request: Request, db: Session = Depends(get_db)):
    admin = require_admin(request, db)
    if not admin:
        return RedirectResponse(url="/auth/login", status_code=302)

    orders = db.query(Order).order_by(Order.created_at.desc()).all()
    return templates.TemplateResponse(request, "admin/orders.html", {
        "orders": orders,
        "user": admin
    })


@router.post("/orders/{order_id}/status")
async def update_order_status(order_id: int, request: Request, db: Session = Depends(get_db)):
    admin = require_admin(request, db)
    if not admin:
        return RedirectResponse(url="/auth/login", status_code=302)

    form = await request.form()
    status = form.get("status")
    order = db.query(Order).filter(Order.id == order_id).first()
    if order:
        order.status = status
        db.commit()
    return RedirectResponse(url="/admin/orders", status_code=302)


@router.get("/products")
def admin_products(request: Request, category: Optional[str] = None, search: Optional[str] = None, db: Session = Depends(get_db)):
    admin = require_admin(request, db)
    if not admin:
        return RedirectResponse(url="/auth/login", status_code=302)

    query = db.query(Product)
    if category:
        query = query.filter(Product.category == category)
    if search:
        query = query.filter(Product.name.ilike(f"%{search}%"))
    products = query.all()
    return templates.TemplateResponse(request, "admin/products.html", {
        "products": products,
        "user": admin,
        "current_category": category,
        "search": search
    })


@router.get("/products/add")
def add_product_page(request: Request, db: Session = Depends(get_db)):
    admin = require_admin(request, db)
    if not admin:
        return RedirectResponse(url="/auth/login", status_code=302)
    return templates.TemplateResponse(request, "admin/add_product.html", {
        "user": admin
    })


@router.post("/products/add")
async def add_product(request: Request, db: Session = Depends(get_db)):
    admin = require_admin(request, db)
    if not admin:
        return RedirectResponse(url="/auth/login", status_code=302)

    form = await request.form()
    product = Product(
        name=form.get("name"),
        description=form.get("description"),
        price=float(form.get("price")),
        stock=int(form.get("stock")),
        image_url=form.get("image_url"),
        category=form.get("category")
    )
    db.add(product)
    db.commit()
    return RedirectResponse(url="/admin/products", status_code=302)


@router.post("/products/delete/{product_id}")
def delete_product(product_id: int, request: Request, db: Session = Depends(get_db)):
    admin = require_admin(request, db)
    if not admin:
        return RedirectResponse(url="/auth/login", status_code=302)

    product = db.query(Product).filter(Product.id == product_id).first()
    if product:
        db.delete(product)
        db.commit()
    return RedirectResponse(url="/admin/products", status_code=302)


@router.get("/products/edit/{product_id}")
def edit_product_page(product_id: int, request: Request, db: Session = Depends(get_db)):
    admin = require_admin(request, db)
    if not admin:
        return RedirectResponse(url="/auth/login", status_code=302)

    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        return RedirectResponse(url="/admin/products", status_code=302)
    return templates.TemplateResponse(request, "admin/edit_product.html", {
        "product": product,
        "user": admin
    })


@router.post("/products/edit/{product_id}")
async def edit_product(product_id: int, request: Request, db: Session = Depends(get_db)):
    admin = require_admin(request, db)
    if not admin:
        return RedirectResponse(url="/auth/login", status_code=302)

    form = await request.form()
    product = db.query(Product).filter(Product.id == product_id).first()
    if product:
        product.name = form.get("name")
        product.description = form.get("description")
        product.price = float(form.get("price"))
        product.stock = int(form.get("stock"))
        product.image_url = form.get("image_url")
        product.category = form.get("category")
        product.discount = int(form.get("discount") or 0)
        db.commit()
    return RedirectResponse(url="/admin/products", status_code=302)