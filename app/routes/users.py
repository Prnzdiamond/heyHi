import os
from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from fastapi.responses import RedirectResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import datetime
import shutil
from app.websocket import manager

from app.auth import create_access_token, hash_password, verify_password, get_current_user
from app.database import db_conn
from app.models import FriendRequest, User
from app.schemas import UserCreate, UserResponse, UserUpdate


router = APIRouter(prefix="/users", tags=['Users'])


@router.post("/register", response_model=UserResponse)
def register_user(user: UserCreate, db: Session = Depends(db_conn)):

    if db.query(User).filter((User.email == user.email) | (User.user_tag == user.user_tag) | (User.phone == user.phone)).first():
        raise HTTPException(status_code=200, detail="User already registered")
    new_user = User(
        email=user.email,
        phone=user.phone,
        user_tag=user.user_tag,
        last_name=user.last_name,
        first_name=user.first_name,
        password=hash_password(user.password)
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


@router.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(db_conn)):
    user = db.query(User).filter(User.email == form_data.username).first()

    if not user or not verify_password(form_data.password, user.password):
        raise HTTPException(
            status_code=401, detail="Unauthorized: Invalid credentials"
        )

    access_token = create_access_token({"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/logout")
def logout(response: Response):
    response.delete_cookie("access_token")
    return {"message": "logged out successfully"}


@router.get("/search", response_model=list[UserResponse])
def search_users(
    query: str = Query(..., description="search users by name tag or phone"),
    db: Session = Depends(db_conn),
    current_user: User = Depends(get_current_user)
):
    users = db.query(User).filter(
        (User.email.ilike(f"%{query}%")) |
        (User.user_tag.ilike(f"%{query}%")) |
        (User.phone.ilike(f"%{query}%"))).all()

    if not users:
        raise HTTPException(status_code=404, detail="No users found")
    return users


@router.get("/me", response_model=UserResponse)
def get_user(
    db: Session = Depends(db_conn),
    current_user: User = Depends(get_current_user),
):

    user = db.query(User).filter(User.id == current_user.id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.put("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    user_update: UserUpdate,
    db: Session = Depends(db_conn),
    current_user: User = Depends(get_current_user)
):
    if user_id != current_user.id:
        raise HTTPException(
            status_code=403, detail="You can only update your own user")

    user_real = db.query(User).filter(User.id == user_id).first()

    if not user_real:
        raise HTTPException(status_code=404, detail="User not found")

    update_data = user_update.dict(exclude_unset=True)

    for key, value in update_data.items():
        setattr(user_real, key, value)

    if "password" in update_data:
        user_real.password = hash_password(update_data['password'])

    db.commit()
    db.refresh(user_real)

    return user_real


@router.post("/upload-profile-pic/{user_id}")
def upload_profile_pic(
    user_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(db_conn),
    current_user: User = Depends(get_current_user)
):
    if user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Invalid user")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    print(file.filename)

    UPLOAD_DIR = "profile_pictures"
    user_folder = f"{UPLOAD_DIR}/{user.id}/images"
    # Create directories if they don’t exist
    os.makedirs(user_folder, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    # Keep file extension
    file_path = f"{user_folder}/{user.id}_{user.user_tag}_{timestamp}{os.path.splitext(file.filename)[1]}"

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    user.profile_pic = file_path
    db.commit()
    db.refresh(user)

    return {"message": "Profile picture uploaded", "file_path": file_path}
