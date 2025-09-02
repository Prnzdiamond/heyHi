from fastapi import FastAPI, Request, Depends
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from app.database import db_conn
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.routes import chat, friend, users
import os

heyHi = FastAPI()

heyHi.include_router(users.router)
heyHi.include_router(friend.router)
heyHi.include_router(chat.router)

heyHi.mount("/profile_pictures", StaticFiles(directory="profile_pictures"), name="profile_pictures")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

heyHi.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))


@heyHi.get("/")
def index(request: Request, db: Session = Depends(db_conn)):
    return templates.TemplateResponse("login.html", {"request": request})


@heyHi.get("/signup")
def signup_page(request: Request):
    return templates.TemplateResponse("signup.html", {"request": request})


@heyHi.get("/chat")
def login(request: Request):
    return templates.TemplateResponse("chat.html", {"request": request})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(heyHi, host="127.0.0.1", port=8000)
