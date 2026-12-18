# controller.py
from pathlib import Path
from typing import List, Optional
from uuid import uuid4

from src.target_job.models import TargetJobModel
from src.user.models import UserModel
from fastapi import HTTPException, UploadFile, status, Depends
from src.utils.db import get_db
from pypdf import PdfReader
from sqlalchemy.orm import Session
from src.user.controller import is_authenticated

UPLOAD_DIR = Path("uploads/cvs")


def extract_text_from_pdf(file_path: Path) -> str:
    reader = PdfReader(str(file_path))
    return "\n".join((page.extract_text() or "") for page in reader.pages).strip()


def create_target_job(
    db: Session,
    user : UserModel,
    role_title: str,
    role_description: str,
    role_skills: List[str],
    target_job_descriptions: List[str],
    cv_file: Optional[UploadFile] = None,
) -> TargetJobModel:
    cv_path_str: Optional[str] = None
    cv_text: Optional[str] = None

    if cv_file is not None:
        if not (cv_file.filename or "").lower().endswith(".pdf"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only .pdf files are allowed",
            )

        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        saved_path = UPLOAD_DIR / f"{user.id}_{uuid4().hex}.pdf"
        with saved_path.open("wb") as buffer:
            buffer.write(cv_file.file.read())

        cv_path_str = str(saved_path)
        cv_text = extract_text_from_pdf(saved_path)

    new_job = TargetJobModel(
        role_title=role_title,
        role_description=role_description,
        role_skills=role_skills,
        target_job_descriptions=target_job_descriptions,
        cv_path=cv_path_str,
        cv_text=cv_text,
        user_id=user.id,
    )

    db.add(new_job)
    db.commit()
    db.refresh(new_job)
    return new_job

# get target job of the user 
def get_target_jobs(db: Session, user: UserModel) -> List[TargetJobModel]:
    return db.query(TargetJobModel).filter(TargetJobModel.user_id == user.id).all()