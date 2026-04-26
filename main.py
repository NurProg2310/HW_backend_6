from fastapi import FastAPI, Request, Form, Depends, Cookie
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from typing import Optional
import json
import jwt
import bcrypt
from datetime import datetime, timedelta

from repositories import UsersRepository, FlowersRepository, PurchasesRepository
from models import User, Flower, Purchase

app = FastAPI()
templates = Jinja2Templates(directory="templates")

SECRET_KEY = "flower_market_secret_key_2024"
ALGORITHM = "HS256"

users_repo = UsersRepository()
flowers_repo = FlowersRepository()
purchases_repo = PurchasesRepository()


def create_jwt(user_id: int) -> str:
    payload = {
        "user_id": user_id,
        "exp": datetime.utcnow() + timedelta(hours=24)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(token: Optional[str] = Cookie(default=None, alias="token")) -> Optional[User]:
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id")
        return users_repo.get_by_id(user_id)
    except Exception:
        return None


def get_cart_ids(cart: Optional[str] = Cookie(default=None)) -> list[int]:
    if not cart:
        return []
    try:
        return json.loads(cart)
    except Exception:
        return []


def tmpl(request: Request, name: str, ctx: dict = {}):
    """Хелпер для новой сигнатуры TemplateResponse (Starlette >= 0.36)"""
    return templates.TemplateResponse(request=request, name=name, context=ctx)


# ─── AUTH ROUTES ────────────────────────────────────────────────────────────

@app.get("/signup", response_class=HTMLResponse)
def signup_form(request: Request):
    return tmpl(request, "signup.html")


@app.post("/signup")
def signup(
    request: Request,
    email: str = Form(),
    full_name: str = Form(),
    password: str = Form(),
):
    if users_repo.get_by_email(email):
        return tmpl(request, "signup.html", {"error": "Пользователь с таким email уже существует"})
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    user = User(id=users_repo.next_id(), email=email, full_name=full_name, password=hashed)
    users_repo.save(user)
    return RedirectResponse("/login", status_code=302)


@app.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    return tmpl(request, "login.html")


@app.post("/login")
def login(
    request: Request,
    email: str = Form(),
    password: str = Form(),
):
    user = users_repo.get_by_email(email)
    if not user or not bcrypt.checkpw(password.encode(), user.password.encode()):
        return tmpl(request, "login.html", {"error": "Неверный email или пароль"})
    token = create_jwt(user.id)
    resp = RedirectResponse("/profile", status_code=302)
    resp.set_cookie("token", token, httponly=True, max_age=86400)
    return resp


@app.get("/profile", response_class=HTMLResponse)
def profile(request: Request, current_user: Optional[User] = Depends(get_current_user)):
    if not current_user:
        return RedirectResponse("/login", status_code=302)
    return tmpl(request, "profile.html", {"user": current_user})


# ─── FLOWERS ROUTES ──────────────────────────────────────────────────────────

@app.get("/flowers", response_class=HTMLResponse)
def flowers_list(request: Request, cart_ids: list[int] = Depends(get_cart_ids)):
    return tmpl(request, "flowers.html", {
        "flowers": flowers_repo.get_all(),
        "cart_ids": cart_ids,
    })


@app.post("/flowers")
def add_flower(
    name: str = Form(),
    count: int = Form(),
    price: float = Form(),
):
    flowers_repo.save(Flower(id=flowers_repo.next_id(), name=name, count=count, price=price))
    return RedirectResponse("/flowers", status_code=302)


# ─── CART ROUTES ─────────────────────────────────────────────────────────────

@app.post("/cart/items")
def add_to_cart(flower_id: int = Form(), cart_ids: list[int] = Depends(get_cart_ids)):
    if flower_id not in cart_ids:
        cart_ids.append(flower_id)
    resp = RedirectResponse("/flowers", status_code=302)
    resp.set_cookie("cart", json.dumps(cart_ids), httponly=True, max_age=86400 * 7)
    return resp


@app.get("/cart/items", response_class=HTMLResponse)
def view_cart(request: Request, cart_ids: list[int] = Depends(get_cart_ids)):
    cart_flowers = [f for fid in cart_ids if (f := flowers_repo.get_by_id(fid))]
    return tmpl(request, "cart.html", {
        "flowers": cart_flowers,
        "total": sum(f.price for f in cart_flowers),
    })


# ─── PURCHASED ROUTES ────────────────────────────────────────────────────────

@app.post("/purchased")
def purchase(
    cart_ids: list[int] = Depends(get_cart_ids),
    current_user: Optional[User] = Depends(get_current_user),
):
    if not current_user:
        return RedirectResponse("/login", status_code=302)
    for flower_id in cart_ids:
        if flowers_repo.get_by_id(flower_id):
            purchases_repo.save(Purchase(user_id=current_user.id, flower_id=flower_id))
    resp = RedirectResponse("/purchased", status_code=302)
    resp.set_cookie("cart", json.dumps([]), httponly=True, max_age=86400 * 7)
    return resp


@app.get("/purchased", response_class=HTMLResponse)
def view_purchased(request: Request, current_user: Optional[User] = Depends(get_current_user)):
    if not current_user:
        return RedirectResponse("/login", status_code=302)
    user_purchases = purchases_repo.get_by_user(current_user.id)
    purchased_flowers = [f for p in user_purchases if (f := flowers_repo.get_by_id(p.flower_id))]
    return tmpl(request, "purchased.html", {
        "flowers": purchased_flowers,
        "total": sum(f.price for f in purchased_flowers),
        "user": current_user,
    })


@app.get("/")
def index():
    return RedirectResponse("/flowers", status_code=302)
