"""FastAPI-powered portfolio website for Raghavikasini A.

Features:
- Server-rendered Jinja2 HTML powered by structured Python data (data.py)
- REST JSON API endpoints (/api/profile, /api/projects, /api/skills, /api/certifications)
- Validated contact submission endpoint (POST /api/contact -> saves to messages.json)
- Auto-generated interactive OpenAPI docs (/docs)

Run:
    python main.py
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import threading
import webbrowser

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
import uvicorn

from data import (
    CERTIFICATIONS,
    PROFILE,
    PROJECTS,
    SKILL_GROUPS,
    get_full_portfolio,
)

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
MESSAGES_FILE = BASE_DIR / "messages.json"
_messages_lock = threading.Lock()

app = FastAPI(
    title="Raghavikasini A — Portfolio API",
    description=(
        "Python + FastAPI portfolio website and structured JSON API showcasing "
        "Raghavikasini A's education, internship, projects, skills, and certifications."
    ),
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


class ContactMessage(BaseModel):
    """Validated contact form inquiry payload."""

    name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=160, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    subject: str = Field(..., min_length=2, max_length=180)
    message: str = Field(..., min_length=5, max_length=3000)


def _save_message(entry: dict[str, str]) -> None:
    """Thread-safely append a contact message to messages.json."""
    with _messages_lock:
        records: list[dict[str, str]] = []
        if MESSAGES_FILE.exists():
            try:
                loaded = json.loads(MESSAGES_FILE.read_text(encoding="utf-8"))
                if isinstance(loaded, list):
                    records = loaded
            except json.JSONDecodeError:
                records = []
        records.append(entry)
        MESSAGES_FILE.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def home(request: Request) -> HTMLResponse:
    """Render the full portfolio homepage from Python data."""
    context = get_full_portfolio()
    projects_by_id = {proj["id"]: proj for proj in PROJECTS}
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            **context,
            "projects_by_id": projects_by_id,
            "current_year": datetime.now().year,
        },
    )


@app.get("/api/health")
async def health_check() -> dict[str, str]:
    """Simple health check endpoint."""
    return {"status": "ok", "framework": "FastAPI", "owner": PROFILE["full_name"]}


@app.get("/api/profile")
async def api_profile() -> dict:
    """Return the complete portfolio profile as JSON."""
    return get_full_portfolio()


@app.get("/api/projects")
async def api_projects(
    category: str | None = Query(
        default=None,
        description="Optional filter: genai, vision, or backend",
    ),
) -> list[dict]:
    """Return all projects, optionally filtered by category."""
    if not category or category == "all":
        return PROJECTS
    cat = category.strip().lower()
    return [p for p in PROJECTS if cat in p["categories"]]


@app.get("/api/projects/{project_id}")
async def api_project_detail(project_id: str) -> dict:
    """Return full details for a single project by ID."""
    for project in PROJECTS:
        if project["id"] == project_id:
            return project
    raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")


@app.get("/api/skills")
async def api_skills() -> list[dict]:
    """Return categorized technical skills."""
    return SKILL_GROUPS


@app.get("/api/certifications")
async def api_certifications(
    category: str | None = Query(
        default=None,
        description="Optional filter: genai, ai, python, or simulation",
    ),
) -> list[dict]:
    """Return all certifications and simulations, optionally filtered by category."""
    if not category or category == "all":
        return CERTIFICATIONS
    cat = category.strip().lower()
    return [c for c in CERTIFICATIONS if c["category"] == cat]


@app.post("/api/contact")
async def api_contact(payload: ContactMessage) -> JSONResponse:
    """Validate and save a visitor message to messages.json."""
    record = {
        "name": payload.name.strip(),
        "email": payload.email.strip(),
        "subject": payload.subject.strip(),
        "message": payload.message.strip(),
        "received_at": datetime.now(timezone.utc).isoformat(),
    }
    _save_message(record)
    return JSONResponse(
        status_code=201,
        content={
            "status": "received",
            "message": f"Thank you, {record['name']}! Your message has been saved.",
        },
    )


def main() -> None:
    """Launch the FastAPI portfolio locally with Uvicorn."""
    host = "127.0.0.1"
    port = 8000
    url = f"http://{host}:{port}/"
    print(f"Starting Python (FastAPI) portfolio at {url}")
    print(f"Interactive API docs available at {url}docs")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    uvicorn.run("main:app", host=host, port=port, reload=True)


if __name__ == "__main__":
    main()
