from dotenv import load_dotenv
import os

load_dotenv()
import ssl
import certifi

ssl._create_default_https_context = lambda: ssl.create_default_context(
    cafile=certifi.where()
)

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse
from contextlib import asynccontextmanager

from app.database import init_db
from app.routers import events, vendors, contracts, payments, tasks, ai_analysis, chat
import os
from dotenv import load_dotenv

load_dotenv(dotenv_path=".env")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Event OS",
    description="AI-Augmented Event Planning System",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(events.router, prefix="/events", tags=["Events"])
app.include_router(vendors.router, prefix="/vendors", tags=["Vendors"])
app.include_router(contracts.router, prefix="/contracts", tags=["Contracts"])
app.include_router(payments.router, prefix="/payments", tags=["Payments"])
app.include_router(tasks.router, prefix="/tasks", tags=["Tasks"])
app.include_router(ai_analysis.router, prefix="/ai", tags=["AI"])
app.include_router(chat.router, prefix="/chat", tags=["Chat"])


@app.get("/")
async def root():
    return RedirectResponse(url="/events/dashboard")
from datetime import datetime, timedelta

def generate_timeline(event_date_str):
    event_date = datetime.strptime(event_date_str, "%Y-%m-%d")

    timeline = [
        {
            "task": "Book venue",
            "due_date": (event_date - timedelta(days=180)).strftime("%Y-%m-%d"),
            "tier": "Tier 1"
        },
        {
            "task": "Confirm vendors",
            "due_date": (event_date - timedelta(days=90)).strftime("%Y-%m-%d"),
            "tier": "Tier 1"
        },
        {
            "task": "Finalize guest count",
            "due_date": (event_date - timedelta(days=30)).strftime("%Y-%m-%d"),
            "tier": "Tier 2"
        },
        {
            "task": "Final walkthrough",
            "due_date": (event_date - timedelta(days=7)).strftime("%Y-%m-%d"),
            "tier": "Tier 2"
        },
        {
            "task": "Day-of setup",
            "due_date": event_date.strftime("%Y-%m-%d"),
            "tier": "Tier 3"
        }
    ]

    return timeline

@app.get("/test-timeline")
def test_timeline():
    return generate_timeline("2026-08-01")
    prompt = data.get("prompt").lower()

    if "wedding" in prompt:
        event_date = "2026-08-01"  # later we’ll extract this dynamically
        timeline = generate_timeline(event_date)

        return {
            "message": "Wedding event created with timeline",
            "timeline": timeline
        }

    return {"message": "I didn’t understand that yet"}


@app.post("/ai")
async def ai_endpoint(data: dict):
    return {
        "brief": "This wedding requires coordination across catering, florals, and photography. Key priorities include finalizing vendor contracts, confirming guest count, and aligning the event timeline. Focus on creating a seamless, elegant guest experience with strong logistical execution."
    }
