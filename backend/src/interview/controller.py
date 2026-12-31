import json
import base64
from fastapi.responses import StreamingResponse 
from fastapi import HTTPException
from sqlalchemy.orm import Session
from langgraph.types import Command
from fastapi import UploadFile
from starlette.concurrency import run_in_threadpool
import re

from src.ai.speech import (
    transcribe_audio,
    transcribe_live_audio,
    generate_speech
)
from src.profile.models import ProfileModel
from src.interview.models import (
    InterviewModel,
    InterviewMessageModel,
    InterviewEvaluationModel,
    InterviewReportModel,
    InterviewCommunicationEvaluationModel
)
from src.interview.dtos import InterviewCreateSchema
from src.target_job.models import TargetJobModel
from src.user.models import UserModel
from src.ai.graph import interview_graph

# Transcribe interview audio into text
async def transcribe_interview_audio(
    interview_id: int,
    audio: UploadFile,
    db: Session,
    user: UserModel,
    live: bool = False
):

    try:
        # 1. Verify interview ownership
        interview = db.query(InterviewModel).filter(
            InterviewModel.id == interview_id,
            InterviewModel.user_id == user.id
        ).first()

        if not interview:
            raise HTTPException(
                status_code=404,
                detail="Interview not found"
            )

        if interview.status != "in_progress":
            raise HTTPException(
                status_code=409,
                detail="Interview is not in progress"
            )

        # 2. Validate audio format
        allowed_types = {
            "audio/webm",
            "audio/ogg",
            "audio/wav",
            "audio/mp4",
            "audio/mpeg"
        }

        content_type = (
            audio.content_type or ""
        ).split(";")[0].lower()

        if content_type not in allowed_types:
            raise HTTPException(
                status_code=415,
                detail="Unsupported audio format"
            )

        # 3. Read audio with 10 MB limit
        audio_bytes = await audio.read(
            10 * 1024 * 1024 + 1
        )

        if not audio_bytes:
            raise HTTPException(
                status_code=400,
                detail="Audio file is empty"
            )

        if len(audio_bytes) > 10 * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail="Audio file exceeds 10 MB limit"
            )

        # 4. Select transcription mode
        transcription_function = (
            transcribe_live_audio if live
            else transcribe_audio
        )

        result = await run_in_threadpool(
            transcription_function,
            audio_bytes
        )

        # 5. Return transcript
        return result

    except RuntimeError:
        raise HTTPException(
            status_code=503,
            detail="Speech recognition model is unavailable"
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    finally:
        await audio.close()

# Create a new interview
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
        experience_level=body.experience_level,
        question_count=body.question_count,
        status="pending"
    )

    db.add(new_interview)
    db.commit()
    db.refresh(new_interview)

    return new_interview


# Save interview messages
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


# Find an already submitted answer
def get_existing_submission(interview_id, submission_id, db):

    return db.query(InterviewMessageModel).filter(
        InterviewMessageModel.interview_id == interview_id,
        InterviewMessageModel.submission_id == submission_id,
        InterviewMessageModel.sender == "user"
    ).first()


# Find technical evaluation of an answer
def get_existing_evaluation(message_id, db):

    return db.query(InterviewEvaluationModel).filter(
        InterviewEvaluationModel.message_id == message_id
    ).first()


# Find an existing report
def get_existing_report(interview_id, db):

    return db.query(InterviewReportModel).filter(
        InterviewReportModel.interview_id == interview_id
    ).first()


# Find the assistant's next message after an answer
def get_next_assistant_message(interview_id, message_id, db):

    return db.query(InterviewMessageModel).filter(
        InterviewMessageModel.interview_id == interview_id,
        InterviewMessageModel.sender == "assistant",
        InterviewMessageModel.id > message_id
    ).order_by(
        InterviewMessageModel.id.asc()
    ).first()


# Prepare initial LangGraph state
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
        "interview_phase": "intro",
        "intro_question_number": 0,
        "evaluation_history": [],
        "communication_evaluation_history": [],
        "question_number": 0,
        "follow_up_count": 0,
        "next_action": None,
        "final_report": None
    }

def stream_graph_text(graph_input, config):

    text_buffer = ""
    for event in interview_graph.stream(
        graph_input,
        config,
        stream_mode="custom"
    ):
        if event.get("type") != "text":
            continue
        text_buffer += event["content"]
        while True:

            # Find a completed sentence.
            match = re.search(
                r'[.!?](?:["\')\]]*)\s+|\n',
                text_buffer
            )

            if match:
                split_position = match.end()

            elif len(text_buffer) >= 120:

                # Avoid creating very long phrases.
                split_position = text_buffer.rfind(
                    " ",
                    0,
                    120
                )

                if split_position <= 0:
                    break

            else:
                break

            phrase = text_buffer[:split_position].strip()
            text_buffer = text_buffer[split_position:].lstrip()

            if not phrase:
                continue

            audio_bytes = generate_speech(phrase)

            yield json.dumps({
                "event": "speech",
                "text": phrase,
                "audio": base64.b64encode(
                    audio_bytes
                ).decode("utf-8")
            }) + "\n"

    # Generate audio for the remaining text.
    remaining_text = text_buffer.strip()

    if remaining_text:

        audio_bytes = generate_speech(remaining_text)

        yield json.dumps({
            "event": "speech",
            "text": remaining_text,
            "audio": base64.b64encode(
                audio_bytes
            ).decode("utf-8")
        }) + "\n"

def stream_interview(
    action,
    interview_id,
    db,
    user,
    message=None,
    submission_id=None
):
    """
    Centralized streaming controller for interview start and answers.
    """
    def send_event(event, **data):
        return json.dumps({
            "event": event,
            **data
        }) + "\n"

    def generate():

        try:

            # Verify interview ownership.
            interview = db.query(InterviewModel).filter(
                InterviewModel.id == interview_id,
                InterviewModel.user_id == user.id
            ).first()

            if not interview:
                yield send_event("error", message="Interview not found")
                return

            config = {
                "configurable": {
                    "thread_id": str(interview.id)
                }
            }
            # START INTERVIEW
            if action == "start":
                if interview.status != "pending":
                    yield send_event(
                        "error",
                        message="Interview has already been started"
                    )
                    return

                target_job = db.query(TargetJobModel).filter(
                    TargetJobModel.id == interview.target_job_id,
                    TargetJobModel.user_id == user.id
                ).first()

                profile = db.query(ProfileModel).filter(
                    ProfileModel.user_id == user.id
                ).first()

                if not target_job or not profile:
                    yield send_event(
                        "error",
                        message="Profile or Target Job not found"
                    )
                    return

                messages = db.query(InterviewMessageModel).filter(
                    InterviewMessageModel.interview_id == interview.id
                ).order_by(
                    InterviewMessageModel.id.asc()
                ).all()

                initial_state = get_interview_context(
                    interview,
                    profile,
                    target_job,
                    messages
                )

                for chunk in stream_graph_text(initial_state, config):
                    yield chunk

                checkpoint = interview_graph.get_state(config)
                result = checkpoint.values or {}

                question = result.get("current_question")

                if not question:
                    yield send_event(
                        "error",
                        message="AI could not generate the first question"
                    )
                    return

                save_interview_message(
                    interview_id=interview.id,
                    sender="assistant",
                    message=question,
                    db=db
                )

                interview.status = "in_progress"
                db.commit()

                yield send_event(
                    "complete",
                    status="in_progress",
                    question=question
                )

            # SUBMIT ANSWER
            elif action == "answer":

                if not message or not submission_id:
                    yield send_event(
                        "error",
                        message="Answer and submission ID are required"
                    )
                    return

                saved_message = get_existing_submission(
                    interview_id,
                    submission_id,
                    db
                )

                if saved_message:

                    if saved_message.message != message:
                        yield send_event(
                            "error",
                            message="Submission ID already used"
                        )
                        return

                else:

                    if interview.status != "in_progress":
                        yield send_event(
                            "error",
                            message="Interview is not in progress"
                        )
                        return

                    saved_message = save_interview_message(
                        interview_id,
                        "user",
                        message,
                        db,
                        submission_id
                    )

                # Return previously generated response on retry.
                next_message = get_next_assistant_message(
                    interview_id,
                    saved_message.id,
                    db
                )

                if next_message:
                    evaluation = get_existing_evaluation(
                        saved_message.id,
                        db
                    )
                    yield send_event(
                        "complete",
                        status=interview.status,
                        question=next_message.message,
                        evaluation=evaluation_to_dict(evaluation)
                    )
                    return
                checkpoint = interview_graph.get_state(config)
                previous_state = checkpoint.values or {}

                answer_phase = previous_state.get(
                    "interview_phase",
                    "main"
                )

                # Resume existing LangGraph checkpoint.
                for chunk in stream_graph_text(
                    Command(resume=message),
                    config
                ):
                    yield chunk

                checkpoint = interview_graph.get_state(config)
                result = checkpoint.values or {}

                evaluation = None

                if answer_phase == "main":

                    history = result.get("evaluation_history", [])

                    if history:

                        saved_evaluation = save_evaluation(
                            interview_id,
                            saved_message.id,
                            history[-1],
                            db
                        )

                        evaluation = evaluation_to_dict(
                            saved_evaluation
                        )

                elif answer_phase == "intro":

                    history = result.get(
                        "communication_evaluation_history",
                        []
                    )

                    if history:

                        save_communication_evaluation(
                            db,
                            interview_id,
                            saved_message.id,
                            history[-1]
                        )

                # Save final report if generated.
                report = result.get("final_report")

                if report:

                    saved_report = save_final_report(
                        interview_id,
                        report,
                        db
                    )

                    interview.status = "completed"
                    db.commit()

                    yield send_event(
                        "complete",
                        status="completed",
                        evaluation=evaluation,
                        report=report_to_dict(saved_report)
                    )

                else:

                    question = result.get("current_question")

                    if question:

                        save_interview_message(
                            interview_id,
                            "assistant",
                            question,
                            db
                        )

                    yield send_event(
                        "complete",
                        status="in_progress",
                        question=question,
                        evaluation=evaluation
                    )

            else:

                yield send_event(
                    "error",
                    message="Invalid interview action"
                )

        except Exception as error:

            db.rollback()

            yield send_event(
                "error",
                message=str(error)
            )

    return StreamingResponse(
        generate(),
        media_type="application/x-ndjson"
    )

# Save technical answer evaluation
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

# Save communication evaluation
def save_communication_evaluation(
    db: Session,
    interview_id: int,
    message_id: int,
    evaluation: dict
):

    existing = db.query(
        InterviewCommunicationEvaluationModel
    ).filter(
        InterviewCommunicationEvaluationModel.message_id == message_id
    ).first()

    if existing:
        return existing

    communication_evaluation = InterviewCommunicationEvaluationModel(
        interview_id=interview_id,
        message_id=message_id,
        clarity=evaluation["clarity"],
        fluency=evaluation["fluency"],
        confidence=evaluation["confidence"],
        relevance=evaluation["relevance"],
        structure=evaluation["structure"],
        feedback=evaluation["feedback"]
    )

    db.add(communication_evaluation)
    db.commit()
    db.refresh(communication_evaluation)

    return communication_evaluation

# Save final interview report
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

# Convert report model into dictionary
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


# Convert evaluation model into dictionary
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


# Get communication report
def get_communication_report(interview_id, db):

    evaluations = db.query(
        InterviewCommunicationEvaluationModel,
        InterviewMessageModel.message
    ).join(
        InterviewMessageModel,
        InterviewCommunicationEvaluationModel.message_id
        == InterviewMessageModel.id
    ).filter(
        InterviewCommunicationEvaluationModel.interview_id
        == interview_id
    ).order_by(
        InterviewCommunicationEvaluationModel.created_at.asc()
    ).all()

    metrics = [
        "clarity",
        "fluency",
        "confidence",
        "relevance",
        "structure"
    ]

    evaluation_list = []

    for evaluation, answer in evaluations:

        evaluation_list.append({
            "message_id": evaluation.message_id,
            "answer": answer,
            "clarity": evaluation.clarity,
            "fluency": evaluation.fluency,
            "confidence": evaluation.confidence,
            "relevance": evaluation.relevance,
            "structure": evaluation.structure,
            "feedback": evaluation.feedback
        })

    average_scores = {}

    for metric in metrics:

        if evaluations:
            total = sum(
                getattr(evaluation, metric)
                for evaluation, answer in evaluations
            )

            average_scores[metric] = round(
                total / len(evaluations), 2
            )

        else:
            average_scores[metric] = 0

    return {
        "average_scores": average_scores,
        "evaluations": evaluation_list
    }

# Resume LangGraph workflow
def resume_interview_graph(message, interview_id, saved_message, db):

    config = {
        "configurable": {
            "thread_id": str(interview_id)
        }
    }

    checkpoint = interview_graph.get_state(config)
    checkpoint_values = checkpoint.values or {}

    answer_phase = checkpoint_values.get(
        "interview_phase",
        "main"
    )

    previous_evaluations = db.query(
        InterviewEvaluationModel
    ).join(
        InterviewMessageModel,
        InterviewEvaluationModel.message_id == InterviewMessageModel.id
    ).filter(
        InterviewEvaluationModel.interview_id == interview_id,
        InterviewMessageModel.id < saved_message.id
    ).count()

    previous_communication_evaluations = db.query(
        InterviewCommunicationEvaluationModel
    ).join(
        InterviewMessageModel,
        InterviewCommunicationEvaluationModel.message_id == InterviewMessageModel.id
    ).filter(
        InterviewCommunicationEvaluationModel.interview_id == interview_id,
        InterviewMessageModel.id < saved_message.id
    ).count()

    evaluation_history = checkpoint_values.get(
        "evaluation_history",
        []
    )

    communication_history = checkpoint_values.get(
        "communication_evaluation_history",
        []
    )

    if answer_phase == "intro":

        answer_already_processed = (
            len(communication_history) > previous_communication_evaluations
        )

    else:

        answer_already_processed = (
            len(evaluation_history) > previous_evaluations
        )

    has_interrupt = any(
        task.interrupts
        for task in checkpoint.tasks
    )

    if has_interrupt and answer_already_processed:
        return checkpoint_values, True

    if has_interrupt:

        result = interview_graph.invoke(
            Command(resume=message),
            config
        )

        return result, False

    result = interview_graph.invoke(
        None,
        config
    )

    return result, False


# Start interview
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
        interview,
        profile,
        target_job,
        messages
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


# Save user answer and process it
def save_user_message(interview_id, message, submission_id, db, user):

    interview = db.query(InterviewModel).filter(
        InterviewModel.id == interview_id,
        InterviewModel.user_id == user.id
    ).first()

    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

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

    next_message = get_next_assistant_message(
        interview_id,
        saved_message.id,
        db
    )

    if next_message:

        existing_evaluation = get_existing_evaluation(
            saved_message.id,
            db
        )

        return {
            "status": "in_progress",
            "question": next_message.message,
            "evaluation": evaluation_to_dict(existing_evaluation)
        }

    config = {
        "configurable": {
            "thread_id": str(interview_id)
        }
    }

    checkpoint = interview_graph.get_state(config)
    checkpoint_values = checkpoint.values or {}

    answer_phase = checkpoint_values.get(
        "interview_phase",
        "main"
    )

    result, already_waiting = resume_interview_graph(
        message,
        interview_id,
        saved_message,
        db
    )

    evaluation = None

    if answer_phase == "main":

        evaluation_history = result.get(
            "evaluation_history",
            []
        )

        if evaluation_history:

            latest_evaluation = evaluation_history[-1]

            existing_evaluation = save_evaluation(
                interview_id=interview_id,
                message_id=saved_message.id,
                evaluation=latest_evaluation,
                db=db
            )

            evaluation = evaluation_to_dict(existing_evaluation)

    elif answer_phase == "intro":

        communication_history = result.get(
            "communication_evaluation_history",
            []
        )

        if communication_history:

            latest_communication = communication_history[-1]

            save_communication_evaluation(
                db=db,
                interview_id=interview_id,
                message_id=saved_message.id,
                evaluation=latest_communication
            )

    if already_waiting or result.get("__interrupt__"):

        question = result.get("current_question")

        if question:

            existing_question = get_next_assistant_message(
                interview_id,
                saved_message.id,
                db
            )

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


# Get interview history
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
        InterviewModel.status.in_([
            "pending",
            "in_progress",
            "completed"
        ])
    ).order_by(
        InterviewModel.created_at.desc()
    ).all()

    history = []

    for interview, role_title, overall_score in interviews:

        completed_questions = db.query(
            InterviewEvaluationModel
        ).filter(
            InterviewEvaluationModel.interview_id == interview.id
        ).count()

        question_count = interview.question_count or 0

        if interview.status == "completed":

            completed_questions = question_count
            progress = 100

        elif interview.status == "pending":

            completed_questions = 0
            progress = 0

        else:

            completed_questions = min(
                completed_questions,
                question_count
            )

            progress = round(
                (completed_questions / question_count) * 100
            ) if question_count > 0 else 0

        history.append({
            "interview_id": interview.id,
            "role_title": role_title,
            "experience_level": interview.experience_level,
            "question_count": question_count,
            "completed_questions": completed_questions,
            "progress": progress,
            "status": interview.status,
            "created_at": interview.created_at,
            "overall_score": overall_score
        })

    return history


# Get saved report of a completed interview
def get_interview_report(interview_id, db, user):

    interview = db.query(InterviewModel).filter(
        InterviewModel.id == interview_id,
        InterviewModel.user_id == user.id
    ).first()

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    if interview.status != "completed":
        raise HTTPException(
            status_code=409,
            detail="Interview is not completed yet"
        )

    report = get_existing_report(interview_id, db)

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Interview report not found"
        )

    communication = get_communication_report(
        interview_id,
        db
    )

    return {
        "interview_id": interview.id,
        "status": interview.status,
        "report": report_to_dict(report),
        "communication": communication
    }


# Resume an existing in-progress interview
def resume_interview(interview_id, db, user):

    interview = db.query(InterviewModel).filter(
        InterviewModel.id == interview_id,
        InterviewModel.user_id == user.id
    ).first()

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    if interview.status != "in_progress":
        raise HTTPException(
            status_code=409,
            detail="Interview is not in progress"
        )

    config = {
        "configurable": {
            "thread_id": str(interview.id)
        }
    }

    checkpoint = interview_graph.get_state(config)
    checkpoint_values = checkpoint.values or {}

    question = checkpoint_values.get("current_question")

    if not question:
        raise HTTPException(
            status_code=409,
            detail="No active interview question found"
        )

    messages = db.query(InterviewMessageModel).filter(
        InterviewMessageModel.interview_id == interview.id
    ).order_by(
        InterviewMessageModel.created_at.asc(),
        InterviewMessageModel.id.asc()
    ).all()

    conversation_history = []

    for message in messages:

        conversation_history.append({
            "sender": message.sender,
            "message": message.message
        })

    return {
        "interview_id": interview.id,
        "status": interview.status,
        "question": question,
        "question_number": checkpoint_values.get(
            "question_number",
            0
        ),
        "question_count": interview.question_count,
        "interview_phase": checkpoint_values.get(
            "interview_phase"
        ),
        "messages": conversation_history
    }


# Delete an interview
def delete_interview(interview_id, db, user):

    interview = db.query(InterviewModel).filter(
        InterviewModel.id == interview_id,
        InterviewModel.user_id == user.id
    ).first()

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    db.delete(interview)
    db.commit()

    return {
        "message": "Interview deleted successfully",
        "interview_id": interview_id
    }
