import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.ai.speech import load_speech_model
from src.interview.router import interview_routes
from src.profile.router import profile_routes
from src.target_job.router import job_routes
from src.user.router import user_routes
from src.utils.db import Base, engine

# Import models so SQLAlchemy registers every table before create_all.
from src.interview import models as _interview_models  # noqa: F401
from src.profile import models as _profile_models  # noqa: F401
from src.target_job import models as _target_job_models  # noqa: F401
from src.user import models as _user_models  # noqa: F401

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        logger.info("Loading Whisper speech model...")
        load_speech_model()
        logger.info("Whisper speech model loaded.")
    except Exception as error:
        logger.warning("Whisper model failed to load: %s", error)
    yield


# Creates missing tables on first startup (schema changes use Alembic).
Base.metadata.create_all(engine)

app = FastAPI(title="CVScope", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://0.0.0.0:5500",
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(user_routes)
app.include_router(profile_routes)
app.include_router(job_routes)
app.include_router(interview_routes)
