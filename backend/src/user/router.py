from fastapi import APIRouter, Request, Depends, status
from sqlalchemy.orm import Session
from src.user.dtos import UserResponseSchema, UserSchema, LoginSchema
from src.utils.db import get_db
from src.user import controller

user_routes = APIRouter(prefix="/user")


@user_routes.post("/register", response_model = UserResponseSchema, status_code = status.HTTP_201_CREATED)
def register(body: UserSchema, db = Depends(get_db)):
    return controller.register(body, db)


@user_routes.post("/login", status_code=status.HTTP_200_OK)
def login(body: LoginSchema, db = Depends(get_db)):
    return controller.login_user(body, db)
