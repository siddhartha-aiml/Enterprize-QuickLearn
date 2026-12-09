import logging
import threading
from contextlib import asynccontextmanager
from typing import Literal, Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from fastapi import FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field

from app.config import settings
from app.pipeline import (
    ensure_schema_migrations,
    generate_deck_from_url,
    get_published_post_count,
    run_ingestion_pipeline,
    seed_initial_posts,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

_pipeline_lock = threading.Lock()
_scheduler: Optional[BackgroundScheduler] = None
_seed_state = {"status": "idle", "last_result": None}


class RunRequest(BaseModel):
    mode: Literal["ingest", "seed"] = "ingest"
    max_sources: Optional[int] = Field(default=None, ge=1, le=25)
    force_seed: bool = False


class GenerateUrlRequest(BaseModel):
    url: str = Field(..., min_length=8, max_length=2000)
    topic: Optional[str] = "auto"


def _run_scheduled_ingestion() -> None:
    if not settings.gemini_api_key:
        logger.info("Scheduled ingestion skipped: GEMINI_API_KEY is not configured.")
        return
    if not _pipeline_lock.acquire(blocking=False):
        logger.info("Scheduled ingestion skipped: another pipeline run is active.")
        return
    try:
        result = run_ingestion_pipeline()
        logger.info("Scheduled ingestion finished: %s", result)
    except Exception as exc:
        logger.exception("Scheduled ingestion failed: %s", exc)
    finally:
        _pipeline_lock.release()


def _startup_seed_if_empty() -> None:
    with _pipeline_lock:
        try:
            ensure_schema_migrations()
            if not settings.seed_on_empty:
                return
            _seed_state["status"] = "running"
            result = seed_initial_posts(force=False)
            _seed_state["status"] = "completed"
            _seed_state["last_result"] = result
        except Exception as exc:
            _seed_state["status"] = f"error: {exc}"
            logger.exception("Initial seed/migration failed: %s", exc)


@asynccontextmanager
async def lifespan(_: FastAPI):
    global _scheduler
    t = threading.Thread(target=_startup_seed_if_empty, daemon=True)
    t.start()

    if settings.enable_scheduler:
        _scheduler = BackgroundScheduler(timezone=settings.ingest_timezone)
        _scheduler.add_job(
            _run_scheduled_ingestion,
            CronTrigger(
                hour=settings.ingest_cron_hour,
                minute=settings.ingest_cron_minute,
                timezone=settings.ingest_timezone,
            ),
            id="daily_content_ingestion",
            replace_existing=True,
        )
        _scheduler.start()
        logger.info(
            "Scheduler started: daily ingestion at %02d:%02d %s",
            settings.ingest_cron_hour,
            settings.ingest_cron_minute,
            settings.ingest_timezone,
        )

    try:
        yield
    finally:
        if _scheduler is not None:
            _scheduler.shutdown(wait=False)


app = FastAPI(title="Quarks Pulse Content Worker", version="1.1.0", lifespan=lifespan)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "storage_backend": settings.storage_backend,
        "gemini_configured": bool(settings.gemini_api_key),
        "seed_state": _seed_state["status"],
        "published_posts": get_published_post_count(),
    }


@app.post("/run")
def trigger_run(
    payload: RunRequest,
    x_admin_key: Optional[str] = Header(default=None, alias="X-Admin-Key"),
):
    if not x_admin_key or x_admin_key != settings.admin_api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

    if not _pipeline_lock.acquire(blocking=False):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A content pipeline job is already running.",
        )

    try:
        if payload.mode == "seed":
            return seed_initial_posts(force=payload.force_seed)
        return run_ingestion_pipeline(max_sources=payload.max_sources)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    finally:
        _pipeline_lock.release()


@app.post("/generate-url")
def generate_url(payload: GenerateUrlRequest):
    if not _pipeline_lock.acquire(timeout=15):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Worker is currently busy generating another deck. Try again in a few seconds.",
        )
    try:
        return generate_deck_from_url(url=payload.url.strip(), topic_hint=payload.topic)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("URL generation failed for %s: %s", payload.url, exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Could not fetch or render URL: {exc}",
        ) from exc
    finally:
        _pipeline_lock.release()
