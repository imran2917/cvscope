from fastapi import APIRouter, BackgroundTasks, Depends, status
from sqlalchemy.orm import Session

from src.user import controller
from src.user.dtos import LoginSchema, UserResponseSchema, UserSchema
from src.utils.db import get_db

user_routes = APIRouter(prefix="/user", tags=["User"])


@user_routes.post("/register", response_model=UserResponseSchema, status_code=status.HTTP_201_CREATED)
def register(
    body: UserSchema,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return controller.register(body, db, background_tasks)


@user_routes.post("/login", status_code=status.HTTP_200_OK)
def login(body: LoginSchema, db: Session = Depends(get_db)):
    return controller.login_user(body, db)
