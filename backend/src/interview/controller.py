
from fastapi import HTTPException
from sqlalchemy.orm import Session

from src.profile.models import ProfileModel
from src.interview.models import InterviewModel, InterviewMessageModel
from src.interview.dtos import InterviewCreateSchema
from src.target_job.models import TargetJobModel
from src.user.models import UserModel


def create_interview(
    body: InterviewCreateSchema,
    db: Session,
    user: UserModel
):

    target_job = db.query(TargetJobModel).filter(
        TargetJobModel.id == body.target_job_id,
        TargetJobModel.user_id == user.id
    ).first()

    if not target_job:
        raise HTTPException(
            status_code=404,
            detail="Target Job not found"
        )

    new_interview = InterviewModel(
        user_id=user.id,
        target_job_id=body.target_job_id,
        interview_type=body.interview_type,
        difficulty=body.difficulty,
        question_count=body.question_count,
        status="pending"
    )

    db.add(new_interview)
    db.commit()
    db.refresh(new_interview)

    return new_interview


def save_interview_message(
    interview_id: int,
    sender: str,
    message: str,
    db: Session
):

    new_message = InterviewMessageModel(
        interview_id=interview_id,
        sender=sender,
        message=message
    )

    db.add(new_message)
    db.commit()
    db.refresh(new_message)

    return new_message


def save_user_message(
    interview_id: int,
    message: str,
    db: Session,
    user: UserModel
):

    interview = db.query(InterviewModel).filter(
        InterviewModel.id == interview_id,
        InterviewModel.user_id == user.id
    ).first()

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    saved_message = save_interview_message(
        interview_id=interview_id,
        sender="user",
        message=message,
        db=db
    )

    return saved_message




def start_interview(
    interview_id: int,
    db: Session,
    user: UserModel
):

    # Get Interview
    interview = db.query(InterviewModel).filter(
        InterviewModel.id == interview_id,
        InterviewModel.user_id == user.id
    ).first()

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    # Get Target Job
    target_job = db.query(TargetJobModel).filter(
        TargetJobModel.id == interview.target_job_id,
        TargetJobModel.user_id == user.id
    ).first()

    if not target_job:
        raise HTTPException(
            status_code=404,
            detail="Target Job not found"
        )

    # Get User Profile
    profile = db.query(ProfileModel).filter(
        ProfileModel.user_id == user.id
    ).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Please complete your profile first"
        )

    # Get Conversation History
    messages = db.query(InterviewMessageModel).filter(
        InterviewMessageModel.interview_id == interview.id
    ).order_by(
        InterviewMessageModel.created_at.asc(),
        InterviewMessageModel.id.asc()
    ).all()

    # Prepare Complete Context
    interview_context = {

        "candidate": {
            "cv_text": profile.cv_text,
            "skills": profile.skills,
            "professional_description": profile.professional_description
        },

        "target_job": {
            "role_title": target_job.role_title,
            "seniority_level": target_job.seniority_level,
            "role_description": target_job.role_description,
            "required_skills": target_job.role_skills,
            "responsibilities": target_job.target_job_descriptions
        },

        "interview": {
            "interview_id": interview.id,
            "interview_type": interview.interview_type,
            "difficulty": interview.difficulty,
            "question_count": interview.question_count
        },

        "conversation_history": [
            {
                "sender": message.sender,
                "message": message.message
            }
            for message in messages
        ]
    }

    return interview_context