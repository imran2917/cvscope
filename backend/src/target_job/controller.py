from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from src.target_job.dtos import TargetJobSchema
from src.target_job.models import TargetJobModel
from src.user.models import UserModel


def get_user_target_job(db: Session, target_job_id: int, user_id: int) -> TargetJobModel:
    job = db.query(TargetJobModel).filter(
        TargetJobModel.id == target_job_id,
        TargetJobModel.user_id == user_id,
    ).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target Job with this ID not found",
        )
    return job


def create_target_job(body: TargetJobSchema, db: Session, user: UserModel) -> TargetJobModel:
    new_job = TargetJobModel(**body.model_dump(), user_id=user.id)
    db.add(new_job)
    db.commit()
    db.refresh(new_job)
    return new_job


def get_target_jobs(db: Session, user: UserModel) -> list[TargetJobModel]:
    return db.query(TargetJobModel).filter(TargetJobModel.user_id == user.id).all()


def update_target_job(body: TargetJobSchema, target_job_id: int, db: Session, user: UserModel) -> TargetJobModel:
    job = get_user_target_job(db, target_job_id, user.id)
    for field, value in body.model_dump().items():
        setattr(job, field, value)
    db.commit()
    db.refresh(job)
    return job


def delete_target_job(target_job_id: int, db: Session, user: UserModel) -> dict:
    job = get_user_target_job(db, target_job_id, user.id)
    db.delete(job)
    db.commit()
    return {"message": "Target Job deleted successfully"}
