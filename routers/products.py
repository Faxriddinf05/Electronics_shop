from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from database import get_db
from models.product import Product
from routers.auth import get_current_user
from fastapi.templating import Jinja2Templates
from typing import Optional
import math

templates = Jinja2Templates(directory="templates")

router = APIRouter(prefix="/products", tags=["products"])


@router.get("/")
def catalog(
    request: Request,
    category: Optional[str] = None,
    search: Optional[str] = None,
    page: int = 1,
    db: Session = Depends(get_db)
):
    user = get_current_user(request, db)
    per_page = 8

    query = db.query(Product)
    if category:
        query = query.filter(Product.category == category)
    if search:
        query = query.filter(Product.name.ilike(f"%{search}%"))

    total = query.count()
    total_pages = math.ceil(total / per_page)
    products = query.offset((page - 1) * per_page).limit(per_page).all()

    return templates.TemplateResponse(request, "catalog.html", {
        "products": products,
        "user": user,
        "current_category": category,
        "search": search,
        "page": page,
        "total_pages": total_pages,
        "total": total
    })


@router.get("/{product_id}")
def product_detail(request: Request, product_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        return {"error": "Product not found"}
    return templates.TemplateResponse(request, "product.html", {"product": product, "user": user})