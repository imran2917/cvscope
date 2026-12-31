import io
from pathlib import Path
from typing import Optional
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status
from pypdf import PdfReader
from sqlalchemy.orm import Session

from src.profile.dtos import ProfileSchema
from src.profile.models import ProfileModel
from src.user.models import UserModel

UPLOAD_DIR = Path("uploads/cvs")
MAX_CV_BYTES = 10 * 1024 * 1024  # 10 MB


def _extract_pdf_text(file_data: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(file_data))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not read PDF file",
        )


def _save_cv_file(cv_file: UploadFile, user_id: int) -> tuple[str, str]:
    filename = (cv_file.filename or "").lower()
    if not filename.endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are allowed",
        )

    file_data = cv_file.file.read(MAX_CV_BYTES + 1)
    if len(file_data) > MAX_CV_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="CV file exceeds 10 MB limit",
        )
    if not file_data.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file",
        )

    # Validate PDF readability before writing it to disk.
    cv_text = _extract_pdf_text(file_data)

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    saved_path = UPLOAD_DIR / f"{user_id}_{uuid4().hex}.pdf"
    saved_path.write_bytes(file_data)

    return str(saved_path), cv_text


def save_profile(
    body: ProfileSchema,
    db: Session,
    user: UserModel,
    cv_file: Optional[UploadFile] = None,
) -> ProfileModel:
    profile = db.query(ProfileModel).filter(ProfileModel.user_id == user.id).first()
    if not profile:
        profile = ProfileModel(user_id=user.id)
        db.add(profile)

    profile.skills = [skill.strip() for skill in body.skills if skill.strip()]
    profile.professional_description = body.professional_description

    if cv_file is not None:
        cv_path, cv_text = _save_cv_file(cv_file, user.id)
        profile.cv_path = cv_path
        profile.cv_text = cv_text

    db.commit()
    db.refresh(profile)
    return profile


def get_profile(db: Session, user: UserModel) -> Optional[ProfileModel]:
    return db.query(ProfileModel).filter(ProfileModel.user_id == user.id).first()
