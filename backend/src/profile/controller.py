
from pathlib import Path
from uuid import uuid4
from typing import Optional

from fastapi import UploadFile, HTTPException, status
from sqlalchemy.orm import Session
from pypdf import PdfReader

from src.profile.models import ProfileModel
from src.profile.dtos import ProfileSchema
from src.user.models import UserModel


UPLOAD_DIR = Path("uploads/cvs")


def save_profile(
    body: ProfileSchema,
    db: Session,
    user: UserModel,
    cv_file: Optional[UploadFile] = None
):

    # Get profile of the authenticated user
    profile = db.query(ProfileModel).filter(
        ProfileModel.user_id == user.id
    ).first()

    # Create profile if it does not exist
    if not profile:
        profile = ProfileModel(user_id=user.id)
        db.add(profile)

    # Convert DTO data into dictionary
    data = body.model_dump()

    profile.skills = data["skills"]
    profile.professional_description = data["professional_description"]

    # Handle CV upload
    if cv_file is not None:

        if not (cv_file.filename or "").lower().endswith(".pdf"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PDF files are allowed"
            )

        file_data = cv_file.file.read()

        if not file_data.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid PDF file"
            )

        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

        saved_path = UPLOAD_DIR / f"{user.id}_{uuid4().hex}.pdf"

        with saved_path.open("wb") as file:
            file.write(file_data)

        # Extract text from PDF
        reader = PdfReader(str(saved_path))

        cv_text = "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        ).strip()

        # Save PDF path and extracted text
        profile.cv_path = str(saved_path)
        profile.cv_text = cv_text

    db.commit()
    db.refresh(profile)

    return profile


def get_profile(db : Session, user : UserModel):
    profile = db.query(ProfileModel).filter(ProfileModel.user_id == user.id).first()
    return profile

