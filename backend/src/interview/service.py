import base64
import json
import re
from typing import Optional

from fastapi import HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from langgraph.types import Command
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from src.ai.graph import interview_graph
from src.ai.speech import generate_speech, transcribe_audio, transcribe_live_audio
from src.interview import repository as repo
from src.interview.dtos import InterviewCreateSchema
from src.interview.models import (
    InterviewEvaluationModel,
    InterviewModel,
    InterviewReportModel,
)
from src.user.models import UserModel

MAX_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_AUDIO_TYPES = {
    "audio/webm",
    "audio/ogg",
    "audio/wav",
    "audio/mp4",
    "audio/mpeg",
}
SENTENCE_BOUNDARY_RE = re.compile(r'[.!?](?:["\')\]]*)\s+|\n')
MAX_TTS_CHUNK_CHARS = 120


# ---------------------------------------------------------------------------
# Helpers & Serializers
# ---------------------------------------------------------------------------

def _graph_config(interview_id: int) -> dict:
    return {"configurable": {"thread_id": str(interview_id)}}


def _ndjson_event(event: str, **data) -> str:
    return json.dumps({"event": event, **data}) + "\n"


def _evaluation_to_dict(evaluation: Optional[InterviewEvaluationModel]) -> Optional[dict]:
    if not evaluation:
        return None
    return {
        "score": evaluation.score,
        "feedback": evaluation.feedback,
        "strengths": evaluation.strengths,
        "improvements": evaluation.improvements,
        "skill_scores": evaluation.skill_scores,
    }


def _report_to_dict(report: Optional[InterviewReportModel]) -> Optional[dict]:
    if not report:
        return None
    return {
        "overall_score": report.overall_score,
        "strengths": report.strengths,
        "weaknesses": report.weaknesses,
        "skill_analysis": report.skill_analysis,
        "recommendations": report.recommendations,
        "summary": report.summary,
    }


def _require_user_interview(db: Session, interview_id: int, user_id: int) -> InterviewModel:
    interview = repo.get_user_interview(db, interview_id, user_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    return interview


def _build_initial_state(interview: InterviewModel, profile, target_job, messages) -> dict:
    return {
        "candidate": {
            "cv_text": profile.cv_text,
            "skills": profile.skills,
            "professional_description": profile.professional_description,
        },
        "target_job": {
            "role_title": target_job.role_title,
            "seniority_level": target_job.seniority_level,
            "role_description": target_job.role_description,
            "required_skills": target_job.role_skills,
            "responsibilities": target_job.target_job_descriptions,
        },
        "interview": {
            "interview_id": interview.id,
            "experience_level": interview.experience_level,
            "question_count": interview.question_count,
        },
        "conversation_history": [
            {"sender": msg.sender, "message": msg.message}
            for msg in messages
        ],
        "current_question": None,
        "current_answer": None,
        "current_evaluation": None,
        "interview_phase": "intro",
        "intro_question_number": 0,
        "question_number": 0,
        "follow_up_count": 0,
        "next_action": None,
        "final_report": None,
        "evaluation_history": [],
        "communication_evaluation_history": [],
    }


def _save_phase_evaluation(
    db: Session,
    interview_id: int,
    message_id: int,
    answer_phase: str,
    graph_state: dict,
) -> Optional[dict]:
    if answer_phase == "main":
        history = graph_state.get("evaluation_history", [])
        if history:
            saved = repo.save_evaluation(db, interview_id, message_id, history[-1])
            return _evaluation_to_dict(saved)
    elif answer_phase == "intro":
        history = graph_state.get("communication_evaluation_history", [])
        if history:
            repo.save_communication_evaluation(db, interview_id, message_id, history[-1])
    return None


def _get_or_save_user_submission(
    db: Session,
    interview: InterviewModel,
    message: str,
    submission_id: str,
):
    saved_message = repo.get_existing_submission(db, interview.id, submission_id)
    if saved_message:
        if saved_message.message != message:
            raise HTTPException(
                status_code=409,
                detail="Submission ID was already used for another answer",
            )
        return saved_message

    if interview.status != "in_progress":
        raise HTTPException(status_code=409, detail="This interview is not currently in progress")

    return repo.save_message(db, interview.id, "user", message, submission_id)


def _resume_graph(db: Session, interview_id: int, message: str, saved_message) -> tuple[dict, bool]:
    config = _graph_config(interview_id)
    checkpoint = interview_graph.get_state(config)
    values = checkpoint.values or {}

    answer_phase = values.get("interview_phase", "main")
    prev_tech_evals, prev_comm_evals = repo.count_previous_evaluations(db, interview_id, saved_message.id)

    if answer_phase == "intro":
        already_processed = len(values.get("communication_evaluation_history", [])) > prev_comm_evals
    else:
        already_processed = len(values.get("evaluation_history", [])) > prev_tech_evals

    has_interrupt = any(task.interrupts for task in checkpoint.tasks)
    if has_interrupt and already_processed:
        return values, True

    graph_input = Command(resume=message) if has_interrupt else None
    result = interview_graph.invoke(graph_input, config)
    return result, False


def _speech_event(phrase: str) -> str:
    audio_bytes = generate_speech(phrase)
    return _ndjson_event(
        "speech",
        text=phrase,
        audio=base64.b64encode(audio_bytes).decode("utf-8"),
    )


def _stream_graph_speech(graph_input, config: dict):
    """Stream LLM text tokens grouped into sentences and convert each chunk to WAV audio."""
    buffer = ""

    for event in interview_graph.stream(graph_input, config, stream_mode="custom"):
        if event.get("type") != "text":
            continue

        buffer += event["content"]

        while True:
            match = SENTENCE_BOUNDARY_RE.search(buffer)
            if match:
                split_at = match.end()
            elif len(buffer) >= MAX_TTS_CHUNK_CHARS:
                split_at = buffer.rfind(" ", 0, MAX_TTS_CHUNK_CHARS)
                if split_at <= 0:
                    break
            else:
                break

            phrase = buffer[:split_at].strip()
            buffer = buffer[split_at:].lstrip()
            if phrase:
                yield _speech_event(phrase)

    remaining = buffer.strip()
    if remaining:
        yield _speech_event(remaining)


# ---------------------------------------------------------------------------
# Public Service Functions
# ---------------------------------------------------------------------------

async def transcribe_interview_audio(
    interview_id: int,
    audio: UploadFile,
    db: Session,
    user: UserModel,
    live: bool = False,
) -> dict:
    try:
        interview = _require_user_interview(db, interview_id, user.id)
        if interview.status != "in_progress":
            raise HTTPException(status_code=409, detail="Interview is not in progress")

        content_type = (audio.content_type or "").split(";")[0].lower()
        if content_type not in ALLOWED_AUDIO_TYPES:
            raise HTTPException(status_code=415, detail="Unsupported audio format")

        audio_bytes = await audio.read(MAX_AUDIO_BYTES + 1)
        if not audio_bytes:
            raise HTTPException(status_code=400, detail="Audio file is empty")
        if len(audio_bytes) > MAX_AUDIO_BYTES:
            raise HTTPException(status_code=413, detail="Audio file exceeds 10 MB limit")

        transcriber = transcribe_live_audio if live else transcribe_audio
        return await run_in_threadpool(transcriber, audio_bytes)

    except RuntimeError:
        raise HTTPException(status_code=503, detail="Speech recognition model is unavailable")
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
    finally:
        await audio.close()


def create_interview(body: InterviewCreateSchema, db: Session, user: UserModel) -> InterviewModel:
    target_job = repo.get_user_target_job(db, body.target_job_id, user.id)
    if not target_job:
        raise HTTPException(status_code=404, detail="Target Job not found")

    return repo.create_interview(
        db=db,
        user_id=user.id,
        target_job_id=body.target_job_id,
        experience_level=body.experience_level,
        question_count=body.question_count,
    )


def start_interview(interview_id: int, db: Session, user: UserModel) -> dict:
    interview = _require_user_interview(db, interview_id, user.id)
    if interview.status != "pending":
        raise HTTPException(status_code=409, detail="This interview has already been started")

    target_job = repo.get_user_target_job(db, interview.target_job_id, user.id)
    if not target_job:
        raise HTTPException(status_code=404, detail="Target Job not found")

    profile = repo.get_user_profile(db, user.id)
    if not profile:
        raise HTTPException(status_code=404, detail="Please complete your profile first")

    messages = repo.get_messages(db, interview.id)
    initial_state = _build_initial_state(interview, profile, target_job, messages)

    result = interview_graph.invoke(initial_state, _graph_config(interview.id))
    question = result.get("current_question")
    if not question:
        raise HTTPException(status_code=500, detail="AI could not generate the first question")

    repo.save_message(db, interview.id, "assistant", question)
    interview.status = "in_progress"
    db.commit()

    return {"interview_id": interview.id, "question": question, "status": interview.status}


def save_user_message(interview_id: int, message: str, submission_id: str, db: Session, user: UserModel) -> dict:
    interview = _require_user_interview(db, interview_id, user.id)
    saved_message = _get_or_save_user_submission(db, interview, message, submission_id)

    if interview.status == "completed":
        return {
            "status": "completed",
            "evaluation": _evaluation_to_dict(repo.get_existing_evaluation(db, saved_message.id)),
            "report": _report_to_dict(repo.get_existing_report(db, interview_id)),
        }

    next_message = repo.get_next_assistant_message(db, interview_id, saved_message.id)
    if next_message:
        return {
            "status": "in_progress",
            "question": next_message.message,
            "evaluation": _evaluation_to_dict(repo.get_existing_evaluation(db, saved_message.id)),
        }

    config = _graph_config(interview_id)
    answer_phase = (interview_graph.get_state(config).values or {}).get("interview_phase", "main")
    result, already_waiting = _resume_graph(db, interview_id, message, saved_message)
    evaluation = _save_phase_evaluation(db, interview_id, saved_message.id, answer_phase, result)

    if already_waiting or result.get("__interrupt__"):
        question = result.get("current_question")
        if question and not repo.get_next_assistant_message(db, interview_id, saved_message.id):
            repo.save_message(db, interview_id, "assistant", question)
        return {"status": "in_progress", "question": question, "evaluation": evaluation}

    raw_report = result.get("final_report")
    saved_report = repo.save_report(db, interview_id, raw_report) if raw_report else repo.get_existing_report(db, interview_id)
    if not saved_report:
        raise HTTPException(status_code=500, detail="Interview processing is incomplete. Please retry.")

    interview.status = "completed"
    db.commit()

    return {"status": "completed", "evaluation": evaluation, "report": _report_to_dict(saved_report)}


def _stream_start(db: Session, interview: InterviewModel, user: UserModel, config: dict):
    if interview.status != "pending":
        yield _ndjson_event("error", message="Interview has already been started")
        return

    target_job = repo.get_user_target_job(db, interview.target_job_id, user.id)
    profile = repo.get_user_profile(db, user.id)
    if not target_job or not profile:
        yield _ndjson_event("error", message="Profile or Target Job not found")
        return

    messages = repo.get_messages(db, interview.id)
    initial_state = _build_initial_state(interview, profile, target_job, messages)

    yield from _stream_graph_speech(initial_state, config)

    question = (interview_graph.get_state(config).values or {}).get("current_question")
    if not question:
        yield _ndjson_event("error", message="AI could not generate the first question")
        return

    repo.save_message(db, interview.id, "assistant", question)
    interview.status = "in_progress"
    db.commit()

    yield _ndjson_event("complete", status="in_progress", question=question)


def _stream_answer(
    db: Session,
    interview: InterviewModel,
    message: Optional[str],
    submission_id: Optional[str],
    config: dict,
):
    if not message or not submission_id:
        yield _ndjson_event("error", message="Answer and submission ID are required")
        return

    try:
        saved_message = _get_or_save_user_submission(db, interview, message, submission_id)
    except HTTPException as error:
        yield _ndjson_event("error", message=error.detail)
        return

    if interview.status == "completed":
        yield _ndjson_event(
            "complete",
            status="completed",
            evaluation=_evaluation_to_dict(repo.get_existing_evaluation(db, saved_message.id)),
            report=_report_to_dict(repo.get_existing_report(db, interview.id)),
        )
        return

    next_message = repo.get_next_assistant_message(db, interview.id, saved_message.id)
    if next_message:
        yield _ndjson_event(
            "complete",
            status=interview.status,
            question=next_message.message,
            evaluation=_evaluation_to_dict(repo.get_existing_evaluation(db, saved_message.id)),
        )
        return

    answer_phase = (interview_graph.get_state(config).values or {}).get("interview_phase", "main")
    yield from _stream_graph_speech(Command(resume=message), config)

    result = interview_graph.get_state(config).values or {}
    evaluation = _save_phase_evaluation(db, interview.id, saved_message.id, answer_phase, result)

    report = result.get("final_report")
    if report:
        saved_report = repo.save_report(db, interview.id, report)
        interview.status = "completed"
        db.commit()
        yield _ndjson_event(
            "complete",
            status="completed",
            evaluation=evaluation,
            report=_report_to_dict(saved_report),
        )
        return

    question = result.get("current_question")
    if question:
        repo.save_message(db, interview.id, "assistant", question)

    yield _ndjson_event("complete", status="in_progress", question=question, evaluation=evaluation)


def stream_interview(
    action: str,
    interview_id: int,
    db: Session,
    user: UserModel,
    message: Optional[str] = None,
    submission_id: Optional[str] = None,
) -> StreamingResponse:
    def generate():
        try:
            interview = repo.get_user_interview(db, interview_id, user.id)
            if not interview:
                yield _ndjson_event("error", message="Interview not found")
                return

            config = _graph_config(interview.id)

            if action == "start":
                yield from _stream_start(db, interview, user, config)
            elif action == "answer":
                yield from _stream_answer(db, interview, message, submission_id, config)
            else:
                yield _ndjson_event("error", message="Invalid interview action")

        except Exception as error:
            db.rollback()
            yield _ndjson_event("error", message=str(error))

    return StreamingResponse(generate(), media_type="application/x-ndjson")


def get_interview_history(db: Session, user: UserModel) -> list[dict]:
    rows = repo.get_history_rows(db, user.id)
    history = []

    for interview, role_title, overall_score, eval_count in rows:
        question_count = interview.question_count or 0
        if interview.status == "completed":
            completed_questions, progress = question_count, 100
        elif interview.status == "pending":
            completed_questions, progress = 0, 0
        else:
            completed_questions = min(int(eval_count), question_count)
            progress = round((completed_questions / question_count) * 100) if question_count > 0 else 0

        history.append({
            "interview_id": interview.id,
            "role_title": role_title,
            "experience_level": interview.experience_level,
            "question_count": question_count,
            "completed_questions": completed_questions,
            "progress": progress,
            "status": interview.status,
            "created_at": interview.created_at,
            "overall_score": overall_score,
        })

    return history


def get_interview_report(interview_id: int, db: Session, user: UserModel) -> dict:
    interview = _require_user_interview(db, interview_id, user.id)
    if interview.status != "completed":
        raise HTTPException(status_code=409, detail="Interview is not completed yet")

    report = repo.get_existing_report(db, interview_id)
    if not report:
        raise HTTPException(status_code=404, detail="Interview report not found")

    return {
        "interview_id": interview.id,
        "status": interview.status,
        "report": _report_to_dict(report),
        "communication": repo.get_communication_report(db, interview_id),
    }


def resume_interview(interview_id: int, db: Session, user: UserModel) -> dict:
    interview = _require_user_interview(db, interview_id, user.id)
    if interview.status != "in_progress":
        raise HTTPException(status_code=409, detail="Interview is not in progress")

    checkpoint_values = interview_graph.get_state(_graph_config(interview.id)).values or {}
    question = checkpoint_values.get("current_question")
    if not question:
        raise HTTPException(status_code=409, detail="No active interview question found")

    messages = repo.get_messages(db, interview.id)
    return {
        "interview_id": interview.id,
        "status": interview.status,
        "question": question,
        "question_number": checkpoint_values.get("question_number", 0),
        "question_count": interview.question_count,
        "interview_phase": checkpoint_values.get("interview_phase"),
        "messages": [{"sender": msg.sender, "message": msg.message} for msg in messages],
    }


def delete_interview(interview_id: int, db: Session, user: UserModel) -> dict:
    interview = _require_user_interview(db, interview_id, user.id)
    db.delete(interview)
    db.commit()
    return {"message": "Interview deleted successfully", "interview_id": interview_id}


def end_interview(interview_id: int, db: Session, user: UserModel) -> dict:
    interview = _require_user_interview(db, interview_id, user.id)
    if interview.status != "in_progress":
        raise HTTPException(status_code=409, detail="Interview is not in progress")

    interview.status = "cancelled"
    db.commit()
    return {"message": "Interview ended successfully", "status": "cancelled"}
