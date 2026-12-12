
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
import app.models


# Application startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


# Create FastAPI application
app = FastAPI(
    title="SlotSync",
    description="Shared Resource Booking System",
    version="1.0.0",
    lifespan=lifespan
)


# Home endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to SlotSync!",
        "status": "Application is running"
    }


# Health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
