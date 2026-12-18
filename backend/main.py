from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.utils.db import Base, engine
from src.target_job.models import TargetJobModel
from src.target_job.router import job_routes
from src.user.router import user_routes



Base.metadata.create_all(engine)
app = FastAPI(title = "Taks Management APP")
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