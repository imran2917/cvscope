
from fastapi import HTTPException
from sqlalchemy.orm import Session
from langgraph.types import Command

from src.profile.models import ProfileModel
from src.interview.models import (
    InterviewModel,
    InterviewMessageModel,
    InterviewEvaluationModel,
    InterviewReportModel
)
from src.interview.dtos import InterviewCreateSchema
from src.target_job.models import TargetJobModel
from src.user.models import UserModel
from src.ai.graph import interview_graph


def create_interview(body: InterviewCreateSchema, db: Session, user: UserModel):

    target_job = db.query(TargetJobModel).filter(
        TargetJobModel.id == body.target_job_id,
        TargetJobModel.user_id == user.id
    ).first()

    if not target_job:
        raise HTTPException(status_code=404, detail="Target Job not found")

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


def save_interview_message(interview_id, sender, message, db):

    new_message = InterviewMessageModel(
        interview_id=interview_id,
        sender=sender,
        message=message
    )

    db.add(new_message)
    db.commit()
    db.refresh(new_message)

    return new_message


def get_interview_context(interview, profile, target_job, messages):

    return {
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
        ],
        "current_question": None,
        "current_answer": None,
        "current_evaluation": None,
        "evaluation_history": [],
        "question_number": 0,
        "follow_up_count": 0,
        "next_action": None,
        "final_report": None
    }


def save_evaluation(interview_id, message_id, evaluation, db):

    new_evaluation = InterviewEvaluationModel(
        interview_id=interview_id,
        message_id=message_id,
        score=evaluation["score"],
        feedback=evaluation["feedback"],
        strengths=evaluation["strengths"],
        improvements=evaluation["improvements"],
        skill_scores=evaluation["skill_scores"]
    )

    db.add(new_evaluation)
    db.commit()
    db.refresh(new_evaluation)

    return new_evaluation


def save_final_report(interview_id, report, db):

    new_report = InterviewReportModel(
        interview_id=interview_id,
        overall_score=report["overall_score"],
        strengths=report["strengths"],
        weaknesses=report["weaknesses"],
        skill_analysis=report["skill_analysis"],
        recommendations=report["recommendations"],
        summary=report["summary"]
    )

    db.add(new_report)
    db.commit()
    db.refresh(new_report)

    return new_report


def start_interview(interview_id, db, user):

    interview = db.query(InterviewModel).filter(
        InterviewModel.id == interview_id,
        InterviewModel.user_id == user.id
    ).first()

    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    if interview.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="This interview has already been started"
        )

    target_job = db.query(TargetJobModel).filter(
        TargetJobModel.id == interview.target_job_id,
        TargetJobModel.user_id == user.id
    ).first()

    if not target_job:
        raise HTTPException(status_code=404, detail="Target Job not found")

    profile = db.query(ProfileModel).filter(
        ProfileModel.user_id == user.id
    ).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Please complete your profile first"
        )

    messages = db.query(InterviewMessageModel).filter(
        InterviewMessageModel.interview_id == interview.id
    ).order_by(
        InterviewMessageModel.created_at.asc(),
        InterviewMessageModel.id.asc()
    ).all()

    initial_state = get_interview_context(
        interview, profile, target_job, messages
    )

    config = {
        "configurable": {
            "thread_id": str(interview.id)
        }
    }

    result = interview_graph.invoke(initial_state, config)

    question = result.get("current_question")

    if not question:
        raise HTTPException(
            status_code=500,
            detail="AI could not generate the first question"
        )

    save_interview_message(
        interview_id=interview.id,
        sender="assistant",
        message=question,
        db=db
    )

    interview.status = "in_progress"
    db.commit()

    return {
        "interview_id": interview.id,
        "question": question,
        "status": interview.status
    }


def save_user_message(interview_id, message, db, user):

    interview = db.query(InterviewModel).filter(
        InterviewModel.id == interview_id,
        InterviewModel.user_id == user.id
    ).first()

    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    if interview.status != "in_progress":
        raise HTTPException(
            status_code=409,
            detail="This interview is not currently in progress"
        )

    saved_message = save_interview_message(
        interview_id=interview_id,
        sender="user",
        message=message,
        db=db
    )

    config = {
        "configurable": {
            "thread_id": str(interview_id)
        }
    }
    checkpoint = interview_graph.get_state(config)

    print("CHECKPOINT VALUES:", checkpoint.values)
    print("NEXT NODE:", checkpoint.next)

    result = interview_graph.invoke(
        Command(resume=message),
        config
    )

    evaluation_history = result.get("evaluation_history")
    evaluation = None
    if evaluation_history:
        evaluation  = evaluation_history[-1]

    if evaluation:
        save_evaluation(
            interview_id=interview_id,
            message_id=saved_message.id,
            evaluation=evaluation,
            db=db
        )

    if result.get("__interrupt__"):

        question = result.get("current_question")

        if question:
            save_interview_message(
                interview_id=interview_id,
                sender="assistant",
                message=question,
                db=db
            )

        return {
            "status": "in_progress",
            "question": question,
            "evaluation": evaluation
        }

    report = result.get("final_report")

    if report:
        save_final_report(
            interview_id=interview_id,
            report=report,
            db=db
        )

    interview.status = "completed"
    db.commit()

    return {
        "status": "completed",
        "evaluation": evaluation,
        "report": report
    }
