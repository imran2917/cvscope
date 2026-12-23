
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from src.interview import controller
from src.interview.dtos import (
    InterviewCreateSchema,
    InterviewResponseSchema,
    InterviewMessageCreateSchema,
    InterviewStartSchema
)
from src.utils.db import get_db
from src.user.controller import is_authenticated
from src.user.models import UserModel


interview_routes = APIRouter(prefix="/interview")


@interview_routes.post(
    "/create",
    response_model=InterviewResponseSchema,
    status_code=status.HTTP_201_CREATED
)
def create_interview(
    body: InterviewCreateSchema,
    db: Session = Depends(get_db),
    user: UserModel = Depends(is_authenticated)
):
    return controller.create_interview(body, db, user)


@interview_routes.post("/start")
def start_interview(
    body: InterviewStartSchema,
    db: Session = Depends(get_db),
    user: UserModel = Depends(is_authenticated)
):
    return controller.start_interview(
        interview_id=body.interview_id,
        db=db,
        user=user
    )
                    

@interview_routes.post("/message")
def save_user_message(
    body: InterviewMessageCreateSchema,
    db: Session = Depends(get_db),
    user: UserModel = Depends(is_authenticated)
):
    return controller.save_user_message(
        interview_id=body.interview_id,
        message=body.message,
        submission_id= body.submission_id,
        db=db,
        user=user
    )




@interview_routes.get("/history")
def get_interview_history(
    db: Session = Depends(get_db),
    user: UserModel = Depends(is_authenticated)
):
    return controller.get_interview_history(
        db=db,
        user=user
    )