from fastapi import FastAPI, Request, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from database import Base, engine, get_db
import models
import models.product

from routers import auth
from routers import products
from routers import cart
from routers import orders
from routers import admin
from routers.auth import get_current_user



Base.metadata.create_all(bind=engine)
app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


app.include_router(auth.router)
app.include_router(products.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(admin.router)


@app.get("/")
def home(request: Request, db = Depends(get_db)):
    user = get_current_user(request, db)
    featured_products = db.query(models.product.Product).limit(4).all()
    return templates.TemplateResponse(request, "home.html", {"user": user, "featured_products": featured_products})



@app.get("/profile")
def profile(request: Request, db = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)
    return templates.TemplateResponse(request, "profile.html", {"user": user})