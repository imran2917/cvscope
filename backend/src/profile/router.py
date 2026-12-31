import json
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from src.profile import controller
from src.profile.dtos import ProfileResponseSchema, ProfileSchema
from src.user.controller import is_authenticated
from src.user.models import UserModel
from src.utils.db import get_db

profile_routes = APIRouter(prefix="/profile", tags=["Profile"])


def _parse_skills(raw_skills: str) -> list[str]:
    try:
        parsed = json.loads(raw_skills)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Skills must be a valid JSON list",
        )
    if not isinstance(parsed, list):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Skills must be a list of strings",
        )
    return [str(skill).strip() for skill in parsed if str(skill).strip()]


@profile_routes.post("/save", response_model=ProfileResponseSchema, status_code=status.HTTP_200_OK)
def save_profile(
    skills: str = Form("[]"),
    professional_description: Optional[str] = Form(None),
    cv_file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    user: UserModel = Depends(is_authenticated),
):
    body = ProfileSchema(
        skills=_parse_skills(skills),
        professional_description=professional_description,
    )
    return controller.save_profile(body, db, user, cv_file)


@profile_routes.get("/me", response_model=Optional[ProfileResponseSchema])
def get_profile(
    db: Session = Depends(get_db),
    user: UserModel = Depends(is_authenticated),
):
    return controller.get_profile(db, user)
