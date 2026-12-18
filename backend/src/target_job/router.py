# routes.py
import json
from typing import List, Optional

from src.target_job import controller
from src.user.models import UserModel
from src.utils.db import get_db
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from src.user.controller import is_authenticated
from src.target_job.dtos import TargetJobResponseSchema

job_routes = APIRouter(prefix="/job", tags=["Target Job"])


@job_routes.post("/target_job",response_model = TargetJobResponseSchema ,status_code=status.HTTP_201_CREATED)
def create_target_job(
    role_title: str = Form(...),
    role_description: str = Form(...),
    role_skills: str = Form(...),
    target_job_descriptions: str = Form("[]"),
    cv_file: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
    user : UserModel = Depends(is_authenticated)
):
    try:
        skills_list: List[str] = json.loads(role_skills)
        descriptions_list: List[str] = json.loads(target_job_descriptions)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="role_skills and target_job_descriptions must be valid JSON lists",
        )

    return controller.create_target_job(
        db=db,
        user = user,
        role_title=role_title,
        role_description=role_description,
        role_skills=skills_list,
        target_job_descriptions=descriptions_list,
        cv_file=cv_file,
    )

@job_routes.get("/target_jobs",response_model=TargetJobResponseSchema ,status_code=status.HTTP_200_OK)
def view_target_job(
    db : Session = Depends(get_db),
    user : UserModel = Depends(is_authenticated)
):
    return controller.get_target_jobs(db, user=user)