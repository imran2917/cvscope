

from fastapi import APIRouter, Depends, Form, File, UploadFile, status
from sqlalchemy.orm import Session
from typing import Optional
import json

from src.profile import controller
from src.profile.dtos import ProfileResponseSchema, ProfileSchema
from src.utils.db import get_db
from src.user.controller import is_authenticated
from src.user.models import UserModel


profile_routes = APIRouter(prefix="/profile", tags=["Profile"])


@profile_routes.post(
    "/save",
    response_model=ProfileResponseSchema,
    status_code=status.HTTP_200_OK
)
def save_profile(
    skills: str = Form("[]"),
    professional_description: Optional[str] = Form(None),
    cv_file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    user: UserModel = Depends(is_authenticated)
):

    skills_list = json.loads(skills)

    body = ProfileSchema(
        skills=skills_list,
        professional_description=professional_description
    )

    return controller.save_profile(body, db, user, cv_file)


@profile_routes.get("/me", response_model = Optional[ProfileResponseSchema])
def get_profile(
    db : Session = Depends(get_db),
    user : UserModel = Depends(is_authenticated)
):
    return controller.get_profile(db, user)