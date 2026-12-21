
from src.target_job.dtos import TargetJobSchema
from sqlalchemy.orm import Session
from src.target_job.models import TargetJobModel
from src.user.models import UserModel


def create_target_job(body: TargetJobSchema, db: Session, user: UserModel):

    data = body.model_dump()

    new_job = TargetJobModel(
        role_title=data["role_title"],
        seniority_level = data["seniority_level"],
        role_description=data["role_description"],
        role_skills=data["role_skills"],
        target_job_descriptions=data["target_job_descriptions"],
        user_id=user.id
    )

    db.add(new_job)
    db.commit()
    db.refresh(new_job)

    return new_job

def get_target_jobs(db: Session, user: UserModel):

    jobs = db.query(TargetJobModel).filter(
        TargetJobModel.user_id == user.id
    ).all()

    return jobs

from fastapi import HTTPException


def update_target_job(
    body: TargetJobSchema,
    target_job_id: int,
    db: Session,
    user: UserModel
):

    one_job = db.query(TargetJobModel).filter(
        TargetJobModel.id == target_job_id,
        TargetJobModel.user_id == user.id
    ).first()

    if not one_job:
        raise HTTPException(
            status_code=404,
            detail="Target Job with this ID not found"
        )

    data = body.model_dump()

    for field, value in data.items():
        setattr(one_job, field, value)

    db.commit()
    db.refresh(one_job)

    return one_job



def delete_target_job(
    target_job_id: int,
    db: Session,
    user: UserModel
):

    one_job = db.query(TargetJobModel).filter(
        TargetJobModel.id == target_job_id,
        TargetJobModel.user_id == user.id
    ).first()

    if not one_job:
        raise HTTPException(
            status_code=404,
            detail="Target Job with this ID not found"
        )

    db.delete(one_job)
    db.commit()

    return {"message": "Target Job deleted successfully"}
