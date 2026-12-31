from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.utils.db import Base, engine
from src.target_job.models import TargetJobModel
from src.target_job.router import job_routes
from src.user.router import user_routes
from src.profile.router import profile_routes
from src.interview.router import interview_routes

from contextlib import asynccontextmanager
from src.ai.speech import load_speech_model


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Loading Whisper speech model...")

    try:
        load_speech_model()
        print("Whisper model loaded successfully.")

    except Exception as error:
        print(f"Whisper model loading failed: {error}")

    yield

Base.metadata.create_all(engine) ## this line of code just execute one time when run it fist time and it didn't change when we make the changes and the table 

app = FastAPI(title = "CVScope", lifespan = lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://0.0.0.0:5500",
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)
# task routes 
app.include_router(job_routes)
# user routes 
app.include_router(user_routes)
# profile routes 
app.include_router(profile_routes)
# ai interview routes 
app.include_router(interview_routes)
