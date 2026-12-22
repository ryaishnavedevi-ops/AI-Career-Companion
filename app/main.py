
from fastapi import FastAPI

from .database import Base, engine
from . import models

from .routes import (
    students,
    resumes,
    recommendations,
    skill_gap,
    applications,
)

from app.routes import (
    students,
    resumes,
    recommendations,
    skill_gap,
    applications,
    interviews,
)


# Create database tables
Base.metadata.create_all(bind=engine)


# Initialize FastAPI application
app = FastAPI(
    title="AI Career Companion",
    description="AI-powered internship application assistant",
    version="1.0.0",
)


# Register API routes
app.include_router(students.router)
app.include_router(resumes.router)
app.include_router(recommendations.router)
app.include_router(skill_gap.router)
app.include_router(applications.router)
app.include_router(interviews.router)
from .routes import conversations, tracker
app.include_router(conversations.router)
app.include_router(tracker.router)


@app.get("/")
def home():
    return {
        "message": "AI Career Companion API is running",
        "milestone": "M4 - Application Tracking and System Validation",
        "status": "success",
    }
