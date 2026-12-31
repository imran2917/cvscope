from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.interview.models import (
    InterviewCommunicationEvaluationModel,
    InterviewEvaluationModel,
    InterviewMessageModel,
    InterviewModel,
    InterviewReportModel,
)
from src.profile.models import ProfileModel
from src.target_job.models import TargetJobModel

COMMUNICATION_METRICS = ("clarity", "fluency", "confidence", "relevance", "structure")


def get_user_interview(db: Session, interview_id: int, user_id: int) -> Optional[InterviewModel]:
    return db.query(InterviewModel).filter(
        InterviewModel.id == interview_id,
        InterviewModel.user_id == user_id,
    ).first()


def get_user_target_job(db: Session, target_job_id: int, user_id: int) -> Optional[TargetJobModel]:
    return db.query(TargetJobModel).filter(
        TargetJobModel.id == target_job_id,
        TargetJobModel.user_id == user_id,
    ).first()


def get_user_profile(db: Session, user_id: int) -> Optional[ProfileModel]:
    return db.query(ProfileModel).filter(ProfileModel.user_id == user_id).first()


def create_interview(
    db: Session,
    user_id: int,
    target_job_id: int,
    experience_level: str,
    question_count: int,
) -> InterviewModel:
    interview = InterviewModel(
        user_id=user_id,
        target_job_id=target_job_id,
        experience_level=experience_level,
        question_count=question_count,
        status="pending",
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)
    return interview


def save_message(
    db: Session,
    interview_id: int,
    sender: str,
    message: str,
    submission_id: Optional[str] = None,
) -> InterviewMessageModel:
    record = InterviewMessageModel(
        interview_id=interview_id,
        sender=sender,
        message=message,
        submission_id=submission_id,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get_messages(db: Session, interview_id: int) -> list[InterviewMessageModel]:
    return (
        db.query(InterviewMessageModel)
        .filter(InterviewMessageModel.interview_id == interview_id)
        .order_by(InterviewMessageModel.created_at.asc(), InterviewMessageModel.id.asc())
        .all()
    )


def get_existing_submission(
    db: Session,
    interview_id: int,
    submission_id: str,
) -> Optional[InterviewMessageModel]:
    return db.query(InterviewMessageModel).filter(
        InterviewMessageModel.interview_id == interview_id,
        InterviewMessageModel.submission_id == submission_id,
        InterviewMessageModel.sender == "user",
    ).first()


def get_next_assistant_message(
    db: Session,
    interview_id: int,
    after_message_id: int,
) -> Optional[InterviewMessageModel]:
    return (
        db.query(InterviewMessageModel)
        .filter(
            InterviewMessageModel.interview_id == interview_id,
            InterviewMessageModel.sender == "assistant",
            InterviewMessageModel.id > after_message_id,
        )
        .order_by(InterviewMessageModel.id.asc())
        .first()
    )


def get_existing_evaluation(db: Session, message_id: int) -> Optional[InterviewEvaluationModel]:
    return db.query(InterviewEvaluationModel).filter(
        InterviewEvaluationModel.message_id == message_id
    ).first()


def save_evaluation(
    db: Session,
    interview_id: int,
    message_id: int,
    evaluation: dict,
) -> InterviewEvaluationModel:
    existing = get_existing_evaluation(db, message_id)
    if existing:
        return existing

    record = InterviewEvaluationModel(
        interview_id=interview_id,
        message_id=message_id,
        score=evaluation["score"],
        feedback=evaluation["feedback"],
        strengths=evaluation["strengths"],
        improvements=evaluation["improvements"],
        skill_scores=evaluation["skill_scores"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def save_communication_evaluation(
    db: Session,
    interview_id: int,
    message_id: int,
    evaluation: dict,
) -> InterviewCommunicationEvaluationModel:
    existing = db.query(InterviewCommunicationEvaluationModel).filter(
        InterviewCommunicationEvaluationModel.message_id == message_id
    ).first()
    if existing:
        return existing

    record = InterviewCommunicationEvaluationModel(
        interview_id=interview_id,
        message_id=message_id,
        clarity=evaluation["clarity"],
        fluency=evaluation["fluency"],
        confidence=evaluation["confidence"],
        relevance=evaluation["relevance"],
        structure=evaluation["structure"],
        feedback=evaluation["feedback"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def count_previous_evaluations(db: Session, interview_id: int, before_message_id: int) -> tuple[int, int]:
    tech_count = (
        db.query(InterviewEvaluationModel)
        .join(InterviewMessageModel, InterviewEvaluationModel.message_id == InterviewMessageModel.id)
        .filter(
            InterviewEvaluationModel.interview_id == interview_id,
            InterviewMessageModel.id < before_message_id,
        )
        .count()
    )
    comm_count = (
        db.query(InterviewCommunicationEvaluationModel)
        .join(InterviewMessageModel, InterviewCommunicationEvaluationModel.message_id == InterviewMessageModel.id)
        .filter(
            InterviewCommunicationEvaluationModel.interview_id == interview_id,
            InterviewMessageModel.id < before_message_id,
        )
        .count()
    )
    return tech_count, comm_count


def get_existing_report(db: Session, interview_id: int) -> Optional[InterviewReportModel]:
    return db.query(InterviewReportModel).filter(
        InterviewReportModel.interview_id == interview_id
    ).first()


def save_report(db: Session, interview_id: int, report: dict) -> InterviewReportModel:
    existing = get_existing_report(db, interview_id)
    if existing:
        return existing

    record = InterviewReportModel(
        interview_id=interview_id,
        overall_score=report["overall_score"],
        strengths=report["strengths"],
        weaknesses=report["weaknesses"],
        skill_analysis=report["skill_analysis"],
        recommendations=report["recommendations"],
        summary=report["summary"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get_communication_report(db: Session, interview_id: int) -> dict:
    rows = (
        db.query(InterviewCommunicationEvaluationModel, InterviewMessageModel.message)
        .join(InterviewMessageModel, InterviewCommunicationEvaluationModel.message_id == InterviewMessageModel.id)
        .filter(InterviewCommunicationEvaluationModel.interview_id == interview_id)
        .order_by(InterviewCommunicationEvaluationModel.created_at.asc())
        .all()
    )

    evaluations = [
        {
            "message_id": item.message_id,
            "answer": answer,
            "clarity": item.clarity,
            "fluency": item.fluency,
            "confidence": item.confidence,
            "relevance": item.relevance,
            "structure": item.structure,
            "feedback": item.feedback,
        }
        for item, answer in rows
    ]

    if rows:
        average_scores = {
            metric: round(sum(getattr(item, metric) for item, _ in rows) / len(rows), 2)
            for metric in COMMUNICATION_METRICS
        }
    else:
        average_scores = {metric: 0 for metric in COMMUNICATION_METRICS}

    return {"average_scores": average_scores, "evaluations": evaluations}


def get_history_rows(db: Session, user_id: int) -> list:
    # Aggregate evaluation counts in a single subquery to avoid N+1 queries.
    eval_counts = (
        db.query(
            InterviewEvaluationModel.interview_id,
            func.count(InterviewEvaluationModel.id).label("eval_count"),
        )
        .group_by(InterviewEvaluationModel.interview_id)
        .subquery()
    )

    return (
        db.query(
            InterviewModel,
            TargetJobModel.role_title,
            InterviewReportModel.overall_score,
            func.coalesce(eval_counts.c.eval_count, 0).label("eval_count"),
        )
        .join(TargetJobModel, InterviewModel.target_job_id == TargetJobModel.id)
        .outerjoin(InterviewReportModel, InterviewModel.id == InterviewReportModel.interview_id)
        .outerjoin(eval_counts, InterviewModel.id == eval_counts.c.interview_id)
        .filter(
            InterviewModel.user_id == user_id,
            InterviewModel.status.in_(["pending", "in_progress", "completed"]),
        )
        .order_by(InterviewModel.created_at.desc())
        .all()
    )
