
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from typing import List

from src.target_job import controller
from src.target_job.dtos import TargetJobSchema, TargetJobResponseSchema
from src.utils.db import get_db
from src.user.controller import is_authenticated
from src.user.models import UserModel


job_routes = APIRouter(prefix="/job")


@job_routes.post(
    "/create",
    response_model=TargetJobResponseSchema,
    status_code=status.HTTP_201_CREATED
)
def create_target_job(
    body: TargetJobSchema,
    db: Session = Depends(get_db),
    user: UserModel = Depends(is_authenticated)
):
    return controller.create_target_job(body, db, user)


@job_routes.get(
    "/all_jobs",
    response_model=List[TargetJobResponseSchema],
    status_code=status.HTTP_200_OK
)
def get_target_jobs(
    db: Session = Depends(get_db),
    user: UserModel = Depends(is_authenticated)
):
    return controller.get_target_jobs(db, user)


@job_routes.put(
    "/update_job/{target_job_id}",
    response_model=TargetJobResponseSchema,
    status_code=status.HTTP_200_OK
)
def update_target_job(
    body: TargetJobSchema,
    target_job_id: int,
    db: Session = Depends(get_db),
    user: UserModel = Depends(is_authenticated)
):
    return controller.update_target_job(body, target_job_id, db, user)

@job_routes.delete(
    "/delete_job/{target_job_id}",
    status_code=status.HTTP_200_OK
)
def delete_target_job(
    target_job_id: int,
    db: Session = Depends(get_db),
    user: UserModel = Depends(is_authenticated)
):
    return controller.delete_target_job(target_job_id, db, user)