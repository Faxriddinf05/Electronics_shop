from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi import APIRouter, Depends, HTTPException, Response, Request
from sqlalchemy.orm import Session
from database import get_db
from models.user import User
from passlib.context import CryptContext
from jose import jwt
import os

SECRET_KEY = "supersecretkey123"
ALGORITHM = "HS256"

templates = Jinja2Templates(directory="templates")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

router = APIRouter(prefix="/auth", tags=["auth"])


def hash_password(password: str):
    return pwd_context.hash(password)


def verify_password(password: str, hashed: str):
    return pwd_context.verify(password, hashed)


def create_token(data: dict):
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("token")
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        user = db.query(User).filter(User.email == email).first()
        return user
    except:
        return None


@router.get("/register")
def register_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    return templates.TemplateResponse(request, "register.html", {"user": user})


@router.post("/register")
async def register(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    name = form.get("name")
    email = form.get("email")
    password = form.get("password")

    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        return templates.TemplateResponse(request, "register.html", {"error": "Email already exists"})

    user = User(name=name, email=email, password_hash=hash_password(password))
    db.add(user)
    db.commit()
    return RedirectResponse(url="/auth/login", status_code=302)


@router.get("/login")
def login_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    return templates.TemplateResponse(request, "login.html", {"user": user})



@router.post("/login")
async def login(request: Request, response: Response, db: Session = Depends(get_db)):
    form = await request.form()
    email = form.get("email")
    password = form.get("password")

    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(request, "login.html", {"error": "Wrong email or password"})

    token = create_token({"sub": user.email})
    redirect = RedirectResponse(url="/", status_code=302)
    redirect.set_cookie("token", token)
    return redirect

@router.get("/logout")
def logout(response: Response):
    redirect = RedirectResponse(url="/", status_code=302)
    redirect.delete_cookie("token")
    return redirect



@router.post("/change-password")
async def change_password(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    form = await request.form()
    current = form.get("current_password")
    new = form.get("new_password")
    confirm = form.get("confirm_password")

    if not verify_password(current, user.password_hash):
        return templates.TemplateResponse(request, "profile.html", {
            "user": user,
            "error": "Current password is incorrect"
        })

    if new != confirm:
        return templates.TemplateResponse(request, "profile.html", {
            "user": user,
            "error": "New passwords do not match"
        })

    user.password_hash = hash_password(new)
    db.commit()
    return templates.TemplateResponse(request, "profile.html", {
        "user": user,
        "success": "Password changed successfully!"
    })