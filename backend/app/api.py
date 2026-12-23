"""Minimal FastAPI backend exposing the existing LangGraph portfolio workflow."""

from __future__ import annotations

import os
import re
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from backend.app.config.settings import get_settings
from backend.app.graph.state import PortfolioState
from backend.app.graph.workflow import build_portfolio_graph
from backend.app.tools.portfolio_tools import analyze_portfolio_metrics, load_portfolio_json

app = FastAPI(
    title="Multi-Agent Investment Portfolio Analyzer API",
    version="1.0.0",
    description="Minimal FastAPI bridge to the 4-agent LangGraph portfolio analyzer.",
)

allowed_origin = os.getenv("FRONTEND_ORIGIN", "*")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[allowed_origin] if allowed_origin != "*" else ["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

_STATE_LOCK = threading.Lock()
_SETTINGS = get_settings()
_ACTIVE_PORTFOLIO_PATH: Path = _SETTINGS.default_portfolio_path
_UPLOADED_PORTFOLIO_PATH: Path = _SETTINGS.default_portfolio_path.parent / "uploaded_portfolio.json"
_JOBS: dict[str, dict[str, Any]] = {}
_LATEST_JOB_ID: str | None = None

SECTION_KEY_MAP = {
    "1": "market_landscape",
    "2": "portfolio_overview",
    "3": "investment_strategy",
    "4": "performance_analysis",
    "5": "recommendations",
    "6": "conclusion",
    "7": "references",
}


def _initial_agents_status() -> list[dict[str, str]]:
    return [
        {
            "id": "team_supervisor",
            "name": "Team Supervisor",
            "role": "Workflow coordinator & router",
            "status": "pending",
            "summary": "Waiting to initialize workflow.",
        },
        {
            "id": "read_portfolio_agent",
            "name": "Read Portfolio Agent",
            "role": "JSON parser & Python financial calculator",
            "status": "pending",
            "summary": "Waiting to analyze portfolio JSON.",
        },
        {
            "id": "search_agent",
            "name": "Search Agent",
            "role": "Tavily financial market search",
            "status": "pending",
            "summary": "Waiting to retrieve market context.",
        },
        {
            "id": "document_writer_agent",
            "name": "Document Writer Agent",
            "role": "Gemini Markdown report synthesizer",
            "status": "pending",
            "summary": "Waiting to generate Markdown report.",
        },
    ]


def parse_report_sections(markdown_text: str) -> dict[str, Any]:
    """Extract the 7 numbered report sections and source URLs from Markdown."""
    sections: dict[str, str] = {key: "" for key in SECTION_KEY_MAP.values()}
    pattern = re.compile(r"^##\s+([1-7])\.\s+(.+)$", re.MULTILINE)
    matches = list(pattern.finditer(markdown_text))

    for index, match in enumerate(matches):
        sec_num = match.group(1)
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(markdown_text)
        body = markdown_text[start:end].strip()
        # Trim trailing section divider if present
        body = re.sub(r"\n+---\s*$", "", body).strip()
        key = SECTION_KEY_MAP.get(sec_num)
        if key:
            sections[key] = body

    urls = sorted(set(re.findall(r"https?://[^\s`)\]>]+", sections.get("references", "") or markdown_text)))
    return {
        "sections": sections,
        "urls": urls,
    }


def _safe_report_path(filename: str) -> Path:
    """Resolve a report filename safely inside the reports/ directory."""
    reports_dir = get_settings().default_reports_dir.resolve()
    candidate = (reports_dir / filename).resolve()
    if candidate.parent != reports_dir or not candidate.is_file() or candidate.suffix.lower() != ".md":
        raise HTTPException(status_code=404, detail="Report file not found.")
    return candidate


def _list_report_files() -> list[dict[str, Any]]:
    """List generated Markdown reports inside reports/, newest first."""
    reports_dir = get_settings().default_reports_dir
    if not reports_dir.exists():
        return []

    items: list[dict[str, Any]] = []
    for path in reports_dir.glob("*.md"):
        stat = path.stat()
        items.append(
            {
                "filename": path.name,
                "created_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
                "size_bytes": stat.st_size,
            }
        )
    items.sort(key=lambda item: item["created_at"], reverse=True)
    return items


def _set_agent(job: dict[str, Any], agent_id: str, status: str, summary: str) -> None:
    for agent in job["agents"]:
        if agent["id"] == agent_id:
            agent["status"] = status
            agent["summary"] = summary
            break


def _run_analysis_job(job_id: str, portfolio_path: Path, reports_dir: Path) -> None:
    """Execute the LangGraph workflow and stream agent progress into job state."""
    try:
        graph = build_portfolio_graph()
        initial_state: PortfolioState = {
            "portfolio_path": str(portfolio_path),
            "reports_dir": str(reports_dir),
            "supervisor_notes": [],
            "agent_history": [],
        }

        accumulated: dict[str, Any] = dict(initial_state)
        with _STATE_LOCK:
            job = _JOBS[job_id]
            _set_agent(job, "team_supervisor", "running", "Initializing LangGraph workflow...")
            job["progress"] = 10

        for update in graph.stream(initial_state, stream_mode="updates"):
            with _STATE_LOCK:
                job = _JOBS[job_id]
                for node_name, node_output in update.items():
                    if not isinstance(node_output, dict):
                        continue
                    for key, value in node_output.items():
                        if key == "agent_history":
                            accumulated["agent_history"] = accumulated.get("agent_history", []) + list(value)
                        else:
                            accumulated[key] = value

                    if node_name == "team_supervisor":
                        next_agent = node_output.get("next_agent", "")
                        notes = node_output.get("supervisor_notes") or []
                        latest_note = notes[-1] if notes else "Coordinating workflow."
                        if next_agent == "read_portfolio_agent":
                            _set_agent(job, "team_supervisor", "running", latest_note)
                            _set_agent(job, "read_portfolio_agent", "running", "Reading JSON and computing weights...")
                            job["progress"] = 25
                        elif next_agent == "search_agent":
                            _set_agent(job, "team_supervisor", "running", latest_note)
                            _set_agent(job, "search_agent", "running", "Querying Tavily financial search...")
                            job["progress"] = 50
                        elif next_agent == "document_writer_agent":
                            _set_agent(job, "team_supervisor", "running", latest_note)
                            _set_agent(job, "document_writer_agent", "running", "Generating Markdown report with Gemini...")
                            job["progress"] = 75
                        elif next_agent == "END":
                            if accumulated.get("error"):
                                _set_agent(job, "team_supervisor", "error", latest_note)
                            else:
                                _set_agent(job, "team_supervisor", "completed", latest_note)
                                job["progress"] = 100

                    elif node_name == "read_portfolio_agent":
                        if node_output.get("error"):
                            _set_agent(job, "read_portfolio_agent", "error", node_output["error"])
                        else:
                            pa = node_output.get("portfolio_analysis", {})
                            _set_agent(
                                job,
                                "read_portfolio_agent",
                                "completed",
                                f"Analyzed {pa.get('asset_count', 0)} assets across "
                                f"{pa.get('sector_count', 0)} sectors (${pa.get('total_invested', 0):,.2f}).",
                            )
                            job["portfolio_analysis"] = pa
                            job["portfolio_metadata"] = node_output.get("portfolio_metadata")
                            job["progress"] = 40

                    elif node_name == "search_agent":
                        mr = node_output.get("market_research", {})
                        status = mr.get("status", "unavailable")
                        if status == "ok":
                            summary = (
                                f"Retrieved {mr.get('result_count', 0)} market sources "
                                f"for query: \"{mr.get('query', '')}\""
                            )
                        else:
                            summary = f"Search unavailable ({mr.get('error_message', 'no results')}); continued safely."
                        _set_agent(job, "search_agent", "completed", summary)
                        job["market_research"] = mr
                        job["progress"] = 65

                    elif node_name == "document_writer_agent":
                        if node_output.get("error"):
                            _set_agent(job, "document_writer_agent", "error", node_output["error"])
                        else:
                            report_path = Path(node_output.get("report_path", ""))
                            markdown_text = node_output.get("report_markdown", "")
                            parsed = parse_report_sections(markdown_text)
                            _set_agent(
                                job,
                                "document_writer_agent",
                                "completed",
                                f"Generated Markdown report: {report_path.name}",
                            )
                            job["report_filename"] = report_path.name
                            job["report_markdown"] = markdown_text
                            job["parsed_sections"] = parsed["sections"]
                            job["report_urls"] = parsed["urls"]
                            job["progress"] = 90

                job["supervisor_notes"] = accumulated.get("supervisor_notes", [])
                job["agent_history"] = accumulated.get("agent_history", [])

        with _STATE_LOCK:
            job = _JOBS[job_id]
            job["finished_at"] = datetime.now(timezone.utc).isoformat()
            if accumulated.get("error"):
                job["status"] = "failed"
                job["error"] = accumulated["error"]
            else:
                job["status"] = "completed"
                job["progress"] = 100

    except Exception as exc:
        with _STATE_LOCK:
            job = _JOBS[job_id]
            job["status"] = "failed"
            job["error"] = str(exc)
            job["finished_at"] = datetime.now(timezone.utc).isoformat()
            _set_agent(job, "team_supervisor", "error", str(exc))


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    """Return backend health and configuration status without exposing secrets."""
    settings = get_settings()
    return {
        "status": "ok",
        "gemini_configured": bool(settings.google_api_key),
        "tavily_configured": bool(settings.tavily_api_key),
        "gemini_model": settings.gemini_model,
    }


@app.get("/api/portfolio")
def get_portfolio() -> dict[str, Any]:
    """Load and return deterministic metrics for the currently active portfolio JSON."""
    with _STATE_LOCK:
        portfolio_path = _ACTIVE_PORTFOLIO_PATH
        is_custom = portfolio_path != get_settings().default_portfolio_path

    try:
        metadata, assets = load_portfolio_json(portfolio_path)
        analysis = analyze_portfolio_metrics(assets)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "active_file": portfolio_path.name,
        "is_custom_upload": is_custom,
        "metadata": metadata,
        "analysis": analysis,
    }


@app.post("/api/portfolio/upload")
async def upload_portfolio(file: UploadFile = File(...)) -> dict[str, Any]:
    """Validate an uploaded JSON file using existing portfolio tools and activate it."""
    if not file.filename or not file.filename.lower().endswith(".json"):
        raise HTTPException(status_code=400, detail="Please upload a valid .json file.")

    raw_bytes = await file.read()
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="Uploaded file must be UTF-8 encoded JSON.") from exc

    temp_path = _UPLOADED_PORTFOLIO_PATH.with_suffix(".tmp.json")
    temp_path.write_text(text, encoding="utf-8")
    try:
        metadata, assets = load_portfolio_json(temp_path)
        analysis = analyze_portfolio_metrics(assets)
    except Exception as exc:
        temp_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Portfolio validation failed: {exc}") from exc

    temp_path.replace(_UPLOADED_PORTFOLIO_PATH)
    with _STATE_LOCK:
        global _ACTIVE_PORTFOLIO_PATH
        _ACTIVE_PORTFOLIO_PATH = _UPLOADED_PORTFOLIO_PATH

    return {
        "message": f"Uploaded and validated '{file.filename}'.",
        "active_file": file.filename,
        "is_custom_upload": True,
        "metadata": metadata,
        "analysis": analysis,
    }


@app.post("/api/portfolio/reset")
def reset_portfolio() -> dict[str, Any]:
    """Switch active portfolio back to the default sample data/portfolio.json."""
    default_path = get_settings().default_portfolio_path
    with _STATE_LOCK:
        global _ACTIVE_PORTFOLIO_PATH
        _ACTIVE_PORTFOLIO_PATH = default_path

    metadata, assets = load_portfolio_json(default_path)
    analysis = analyze_portfolio_metrics(assets)
    return {
        "message": "Switched back to sample portfolio (data/portfolio.json).",
        "active_file": default_path.name,
        "is_custom_upload": False,
        "metadata": metadata,
        "analysis": analysis,
    }


@app.post("/api/analysis/start")
def start_analysis() -> dict[str, Any]:
    """Start the 4-agent LangGraph workflow asynchronously."""
    settings = get_settings()
    if not settings.google_api_key:
        raise HTTPException(
            status_code=400,
            detail="GOOGLE_API_KEY is missing in backend .env configuration.",
        )

    with _STATE_LOCK:
        global _LATEST_JOB_ID
        if _LATEST_JOB_ID and _JOBS[_LATEST_JOB_ID]["status"] == "running":
            return _JOBS[_LATEST_JOB_ID]

        job_id = str(uuid.uuid4())[:8]
        portfolio_path = _ACTIVE_PORTFOLIO_PATH
        job: dict[str, Any] = {
            "job_id": job_id,
            "status": "running",
            "progress": 5,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "finished_at": None,
            "portfolio_file": portfolio_path.name,
            "agents": _initial_agents_status(),
            "supervisor_notes": [],
            "agent_history": [],
            "portfolio_metadata": None,
            "portfolio_analysis": None,
            "market_research": None,
            "report_filename": None,
            "report_markdown": "",
            "parsed_sections": {},
            "report_urls": [],
            "error": None,
        }
        _JOBS[job_id] = job
        _LATEST_JOB_ID = job_id

    worker = threading.Thread(
        target=_run_analysis_job,
        args=(job_id, portfolio_path, settings.default_reports_dir),
        daemon=True,
    )
    worker.start()

    with _STATE_LOCK:
        return dict(_JOBS[job_id])


@app.get("/api/analysis/latest")
def get_latest_analysis() -> dict[str, Any]:
    """Return the latest in-memory analysis job, or idle status if none has run yet."""
    with _STATE_LOCK:
        if _LATEST_JOB_ID and _LATEST_JOB_ID in _JOBS:
            return dict(_JOBS[_LATEST_JOB_ID])

    return {
        "job_id": None,
        "status": "idle",
        "progress": 0,
        "agents": _initial_agents_status(),
        "supervisor_notes": [],
        "agent_history": [],
        "report_filename": None,
        "report_markdown": "",
        "parsed_sections": {},
        "report_urls": [],
        "error": None,
    }


@app.get("/api/analysis/status/{job_id}")
def get_analysis_status(job_id: str) -> dict[str, Any]:
    """Return status and outputs for a specific analysis job."""
    with _STATE_LOCK:
        job = _JOBS.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Analysis job not found.")
        return dict(job)


@app.get("/api/reports")
def list_reports() -> dict[str, Any]:
    """List generated Markdown reports inside the reports/ directory."""
    return {"reports": _list_report_files()}


@app.get("/api/reports/{filename}")
def get_report(filename: str) -> dict[str, Any]:
    """Return raw Markdown and parsed structured sections for a report file."""
    path = _safe_report_path(filename)
    content = path.read_text(encoding="utf-8")
    parsed = parse_report_sections(content)
    return {
        "filename": path.name,
        "content": content,
        "sections": parsed["sections"],
        "urls": parsed["urls"],
    }


@app.get("/api/reports/{filename}/download")
def download_report(filename: str) -> FileResponse:
    """Download a generated Markdown report file."""
    path = _safe_report_path(filename)
    return FileResponse(
        path=path,
        media_type="text/markdown; charset=utf-8",
        filename=path.name,
    )
