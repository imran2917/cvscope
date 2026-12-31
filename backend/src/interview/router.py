
from fastapi import APIRouter, Depends, status, UploadFile, File
from sqlalchemy.orm import Session
from pydantic import BaseModel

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
from typing import Literal
class InterviewStreamSchema(BaseModel):
    action: Literal["start", "answer"]
    interview_id: int
    message: str | None = None
    submission_id: str | None = None
interview_routes = APIRouter(prefix="/interview")

@interview_routes.post("/stream")
def stream_interview(
    body: InterviewStreamSchema,
    db: Session = Depends(get_db),
    user: UserModel = Depends(is_authenticated)
):
    return controller.stream_interview(
        action=body.action,
        interview_id=body.interview_id,
        message=body.message,
        submission_id=body.submission_id,
        db=db,
        user=user
    )

# Create a new interview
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


# Start an interview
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


# Submit an interview answer
@interview_routes.post("/message")
def save_user_message(
    body: InterviewMessageCreateSchema,
    db: Session = Depends(get_db),
    user: UserModel = Depends(is_authenticated)
):
    return controller.save_user_message(
        interview_id=body.interview_id,
        message=body.message,
        submission_id=body.submission_id,
        db=db,
        user=user
    )


# Get interview history
@interview_routes.get("/history")
def get_interview_history(
    db: Session = Depends(get_db),
    user: UserModel = Depends(is_authenticated)
):
    return controller.get_interview_history(
        db=db,
        user=user
    )

# Get saved final report
@interview_routes.get("/report/{interview_id}")
def get_interview_report(
    interview_id: int,
    db: Session = Depends(get_db),
    user: UserModel = Depends(is_authenticated)
):
    return controller.get_interview_report(
        interview_id=interview_id,
        db=db,
        user=user
    )

@interview_routes.get("/resume/{interview_id}")
def resume_interview(
    interview_id: int,
    db: Session = Depends(get_db),
    user: UserModel = Depends(is_authenticated)
):
    return controller.resume_interview(
        interview_id=interview_id,
        db=db,
        user=user
    )

@interview_routes.delete("/{interview_id}")
def delete_interview(
    interview_id: int,
    db : Session = Depends(get_db),
    user : UserModel = Depends(is_authenticated)
):
    return controller.delete_interview(
        interview_id=interview_id,
        db = db,
        user = user
    )
# Transcribe interview audio
@interview_routes.post("/transcribe")
async def transcribe_audio(
    interview_id: int,
    audio: UploadFile = File(...),
    live: bool = False,
    db: Session = Depends(get_db),
    user: UserModel = Depends(is_authenticated)
):

    return await controller.transcribe_interview_audio(
        interview_id=interview_id,
        audio=audio,
        db=db,
        user=user,
        live=live
    )