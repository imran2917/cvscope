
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

# This would execute when would hid the endpoint of the start interview and then inter wold create and saved in the database 
def create_interview(body: InterviewCreateSchema, db: Session, user: UserModel):
    # first of all we would check that the target job exist in the database or not
    target_job = db.query(TargetJobModel).filter(
        TargetJobModel.id == body.target_job_id,
        TargetJobModel.user_id == user.id
    ).first()

    if not target_job:
        raise HTTPException(status_code=404, detail="Target Job not found")

    new_interview = InterviewModel(
        user_id=user.id,
        target_job_id=body.target_job_id,
        experience_level=body.experience_level,
        question_count=body.question_count,
        status="pending"
    )

    db.add(new_interview)
    db.commit()
    db.refresh(new_interview)

    return new_interview


def save_interview_message(
    interview_id,
    sender,
    message,
    db,
    submission_id=None
):

    new_message = InterviewMessageModel(
        interview_id=interview_id,
        sender=sender,
        message=message,
        submission_id=submission_id
    )

    db.add(new_message)
    db.commit()
    db.refresh(new_message)

    return new_message


def get_existing_submission(interview_id, submission_id, db):

    return db.query(InterviewMessageModel).filter(
        InterviewMessageModel.interview_id == interview_id,
        InterviewMessageModel.submission_id == submission_id,
        InterviewMessageModel.sender == "user"
    ).first()


def get_existing_evaluation(message_id, db):

    return db.query(InterviewEvaluationModel).filter(
        InterviewEvaluationModel.message_id == message_id
    ).first()


def get_existing_report(interview_id, db):

    return db.query(InterviewReportModel).filter(
        InterviewReportModel.interview_id == interview_id
    ).first()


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
            "experience_level": interview.experience_level,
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

    existing_evaluation = get_existing_evaluation(message_id, db)

    if existing_evaluation:
        return existing_evaluation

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

    existing_report = get_existing_report(interview_id, db)

    if existing_report:
        return existing_report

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


def report_to_dict(report):

    if not report:
        return None

    return {
        "overall_score": report.overall_score,
        "strengths": report.strengths,
        "weaknesses": report.weaknesses,
        "skill_analysis": report.skill_analysis,
        "recommendations": report.recommendations,
        "summary": report.summary
    }


def evaluation_to_dict(evaluation):

    if not evaluation:
        return None

    return {
        "score": evaluation.score,
        "feedback": evaluation.feedback,
        "strengths": evaluation.strengths,
        "improvements": evaluation.improvements,
        "skill_scores": evaluation.skill_scores
    }


def resume_interview_graph(message, interview_id, saved_message, db):

    config = {
        "configurable": {
            "thread_id": str(interview_id)
        }
    }

    checkpoint = interview_graph.get_state(config)

    # Count evaluations belonging to earlier answers.

    previous_evaluations = db.query(
        InterviewEvaluationModel
    ).join(
        InterviewMessageModel,
        InterviewEvaluationModel.message_id == InterviewMessageModel.id
    ).filter(
        InterviewEvaluationModel.interview_id == interview_id,
        InterviewMessageModel.id < saved_message.id
    ).count()

    checkpoint_values = checkpoint.values or {}

    evaluation_history = checkpoint_values.get(
        "evaluation_history",
        []
    )

    answer_already_processed = (
        len(evaluation_history) > previous_evaluations
    )

    has_interrupt = any(
        task.interrupts
        for task in checkpoint.tasks
    )

    # The graph already processed this answer and is waiting
    # for the next answer.

    if has_interrupt and answer_already_processed:
        return checkpoint_values, True

    # The graph is waiting for this submitted answer.

    if has_interrupt:
        result = interview_graph.invoke(
            Command(resume=message),
            config
        )

        return result, False

    # The graph previously failed at a node.
    # Continue from its saved checkpoint.

    result = interview_graph.invoke(
        None,
        config
    )

    return result, False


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


def save_user_message(interview_id, message, submission_id, db, user):

    interview = db.query(InterviewModel).filter(
        InterviewModel.id == interview_id,
        InterviewModel.user_id == user.id
    ).first()

    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    # First check whether this submission already exists.

    saved_message = get_existing_submission(
        interview_id,
        submission_id,
        db
    )

    if saved_message:

        if saved_message.message != message:
            raise HTTPException(
                status_code=409,
                detail="Submission ID was already used for another answer"
            )

    else:

        if interview.status != "in_progress":
            raise HTTPException(
                status_code=409,
                detail="This interview is not currently in progress"
            )

        saved_message = save_interview_message(
            interview_id=interview_id,
            sender="user",
            message=message,
            db=db,
            submission_id=submission_id
        )

    # If the interview is already completed, return saved data.

    if interview.status == "completed":

        evaluation = get_existing_evaluation(
            saved_message.id,
            db
        )

        report = get_existing_report(
            interview_id,
            db
        )

        return {
            "status": "completed",
            "evaluation": evaluation_to_dict(evaluation),
            "report": report_to_dict(report)
        }

    # Check whether this answer already has an evaluation.

    existing_evaluation = get_existing_evaluation(
        saved_message.id,
        db
    )

    if existing_evaluation:

        next_message = db.query(InterviewMessageModel).filter(
            InterviewMessageModel.interview_id == interview_id,
            InterviewMessageModel.sender == "assistant",
            InterviewMessageModel.id > saved_message.id
        ).order_by(
            InterviewMessageModel.id.asc()
        ).first()

        if next_message:

            return {
                "status": "in_progress",
                "question": next_message.message,
                "evaluation": evaluation_to_dict(existing_evaluation)
            }

    # Continue or recover the LangGraph workflow.

    result, already_waiting = resume_interview_graph(
        message,
        interview_id,
        saved_message,
        db
    )

    evaluation_history = result.get("evaluation_history", [])

    evaluation = None

    if evaluation_history:
        evaluation = evaluation_history[-1]

    if evaluation:

        existing_evaluation = save_evaluation(
            interview_id=interview_id,
            message_id=saved_message.id,
            evaluation=evaluation,
            db=db
        )

        evaluation = evaluation_to_dict(existing_evaluation)

    # If the graph is waiting for the next answer,
    # save its question if it is not already saved.

    if already_waiting or result.get("__interrupt__"):

        question = result.get("current_question")

        if question:

            existing_question = db.query(
                InterviewMessageModel
            ).filter(
                InterviewMessageModel.interview_id == interview_id,
                InterviewMessageModel.sender == "assistant",
                InterviewMessageModel.id > saved_message.id,
                InterviewMessageModel.message == question
            ).first()

            if not existing_question:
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

    # Save the final report when the graph has completed.

    report = result.get("final_report")

    if report:
        saved_report = save_final_report(
            interview_id=interview_id,
            report=report,
            db=db
        )

        report = report_to_dict(saved_report)

    else:
        saved_report = get_existing_report(interview_id, db)

        if saved_report:
            report = report_to_dict(saved_report)

    if not report:
        raise HTTPException(
            status_code=500,
            detail="Interview processing is incomplete. Please retry."
        )

    interview.status = "completed"
    db.commit()

    return {
        "status": "completed",
        "evaluation": evaluation,
        "report": report
    }



def get_interview_history(db, user):

    interviews = db.query(
        InterviewModel,
        TargetJobModel.role_title,
        InterviewReportModel.overall_score
    ).join(
        TargetJobModel,
        InterviewModel.target_job_id == TargetJobModel.id
    ).outerjoin(
        InterviewReportModel,
        InterviewModel.id == InterviewReportModel.interview_id
    ).filter(
        InterviewModel.user_id == user.id,
        InterviewModel.status.in_(["pending", "completed"])
    ).order_by(
        InterviewModel.created_at.desc()
    ).all()

    history = []

    for interview, role_title, overall_score in interviews:

        if interview.status == "completed":
            completed_questions = interview.question_count
            progress = 100
        else:
            completed_questions = 0
            progress = 0

        history.append({
            "interview_id": interview.id,
            "role_title": role_title,
            "experience_level": interview.experience_level,
            "question_count": interview.question_count,
            "completed_questions": completed_questions,
            "progress": progress,
            "status": interview.status,
            "created_at": interview.created_at,
            "overall_score": overall_score
        })

    return history