
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.database import Base, engine
from app.db import models

from app.api.routes.devices import router as devices_router
from app.api.routes.incidents import router as incidents_router
from app.api.routes.monitoring import router as monitoring_router
from app.api.routes.dashboard import router as dashboard_router

from app.monitoring.scheduler import scheduler, start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)

    start_scheduler()
    yield

    if scheduler.running:
        scheduler.shutdown(wait=False)


app = FastAPI(
    title="NetPulse API",
    description="Network Monitoring and Incident Management Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(devices_router, prefix="/api/v1")
app.include_router(incidents_router, prefix="/api/v1")
app.include_router(monitoring_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")


@app.get("/")
def root():
    return {
        "message": "Welcome to NetPulse API",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "NetPulse",
    }
