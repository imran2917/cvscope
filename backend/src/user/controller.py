from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from fastapi import BackgroundTasks, Depends, HTTPException, Request, status
from pwdlib import PasswordHash
from sqlalchemy import or_
from sqlalchemy.orm import Session

from src.user.dtos import LoginSchema, UserSchema
from src.user.models import UserModel
from src.utils.db import get_db
from src.utils.email import send_welcome_email
from src.utils.settings import settings

password_hasher = PasswordHash.recommended()


def get_password_hash(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hasher.verify(plain_password, hashed_password)


def register(
    body: UserSchema,
    db: Session,
    background_tasks: Optional[BackgroundTasks] = None,
) -> UserModel:
    username = body.username.strip()
    email = body.email.strip()
    name = body.name.strip()

    existing_user = db.query(UserModel).filter(
        or_(UserModel.username == username, UserModel.email == email)
    ).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User Already Exist",
        )

    new_user = UserModel(
        name=name,
        email=email,
        username=username,
        hash_password=get_password_hash(body.password),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    if background_tasks is not None:
        background_tasks.add_task(send_welcome_email, new_user.email, new_user.name, new_user.username)

    return new_user


def login_user(body: LoginSchema, db: Session) -> dict:
    user = db.query(UserModel).filter(UserModel.username == body.username).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Username Does not exist",
        )

    if not verify_password(body.password, user.hash_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Wrong Password",
        )

    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.EXP_TIME)
    token = jwt.encode(
        {"id": user.id, "exp": expires_at},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    return {"token": token}


def is_authenticated(request: Request, db: Session = Depends(get_db)) -> UserModel:
    auth_header = request.headers.get("Authorization")
    if not auth_header:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized Access",
        )

    token = auth_header.split()[-1]
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please login again.",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )

    user_id = payload.get("id")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized User",
        )

    user = db.query(UserModel).filter(UserModel.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized User",
        )

    return user
