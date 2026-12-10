import io
import re
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional
from uuid import UUID, uuid4

import httpx
from fastapi import FastAPI, Header, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from PIL import Image

from app.config import settings
from app.db import close_pool, get_conn, init_pool
from app.recommender import (
    apply_interaction_updates,
    compute_cold_start_embedding,
    get_bookmarked_posts,
    get_daily_pulse,
    get_playbooks,
    get_post_by_id,
    get_ranked_feed,
    get_skill_radar,
)
from app.schemas import (
    AdminIngestRequest,
    BookmarksResponse,
    DailyPulseResponse,
    EventBatchRequest,
    EventBatchResponse,
    FeedResponse,
    HealthResponse,
    LLMConfigResponse,
    LLMConfigUpdateRequest,
    LLMTestRequest,
    LLMTestResponse,
    PlaybooksListResponse,
    PostResponse,
    ProfileResponse,
    ProfileUpsertRequest,
    SkillRadarResponse,
    StudioGenerateRequest,
    StudioGenerateResponse,
    TrackType,
)


def _ensure_schema() -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "ALTER TABLE posts ADD COLUMN IF NOT EXISTS metadata JSONB NOT NULL DEFAULT '{}'::jsonb;"
            )
            cur.execute(
                """
                DO $$
                BEGIN
                    ALTER TABLE interactions DROP CONSTRAINT IF EXISTS interactions_event_type_check;
                    ALTER TABLE interactions ADD CONSTRAINT interactions_event_type_check CHECK (
                        event_type IN (
                            'impression', 'dwell', 'swipe_complete', 'save', 'unsave',
                            'click_source', 'depth_too_basic', 'depth_just_right', 'depth_too_deep',
                            'pulse_check_correct', 'pulse_check_wrong'
                        )
                    );
                END $$;
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS app_settings (
                    key VARCHAR(64) PRIMARY KEY,
                    value JSONB NOT NULL DEFAULT '{}'::jsonb,
                    updated_at TIMESTAMPTZ DEFAULT NOW()
                );
                """
            )
        conn.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_pool()
    try:
        _ensure_schema()
    except Exception:
        pass
    try:
        yield
    finally:
        close_pool()


app = FastAPI(
    title="Quarks Pulse API",
    version="1.2.0",
    description="Dual-Track AI, Data, DevOps/MLOps & Multi-Cloud Visual Learning Feed API",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.cors_origins.split(",")] if settings.cors_origins else ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _parse_profile_id(x_profile_id: Optional[str]) -> Optional[UUID]:
    if not x_profile_id:
        return None
    try:
        return UUID(x_profile_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid X-Profile-Id header; expected a valid UUID.",
        ) from exc


def _load_profile(conn, profile_id: Optional[UUID]):
    if profile_id is None:
        return None
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, track, focus_topics, depth_level, topic_depths, preference_embedding
            FROM user_profiles
            WHERE id = %s
            """,
            (profile_id,),
        )
        return cur.fetchone()


@app.get("/api/v1/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) AS cnt FROM posts WHERE status = 'published'")
                count = int(cur.fetchone()["cnt"])
        return HealthResponse(status="ok", database="connected", published_posts=count)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database unavailable: {exc}",
        ) from exc


@app.post("/api/v1/profiles", response_model=ProfileResponse)
def upsert_profile(
    payload: ProfileUpsertRequest,
    x_profile_id: Optional[str] = Header(default=None, alias="X-Profile-Id"),
) -> ProfileResponse:
    profile_id = _parse_profile_id(x_profile_id) or uuid4()

    with get_conn() as conn:
        cold_start_vec = compute_cold_start_embedding(
            conn,
            track=payload.track,
            focus_topics=payload.focus_topics,
            depth_level=payload.depth_level,
        )

        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO user_profiles (
                    id, track, focus_topics, depth_level, topic_depths, preference_embedding, updated_at
                )
                VALUES (%s, %s, %s, %s, '{}'::jsonb, %s, NOW())
                ON CONFLICT (id) DO UPDATE SET
                    track = EXCLUDED.track,
                    focus_topics = EXCLUDED.focus_topics,
                    depth_level = EXCLUDED.depth_level,
                    topic_depths = '{}'::jsonb,
                    preference_embedding = COALESCE(EXCLUDED.preference_embedding, user_profiles.preference_embedding),
                    updated_at = NOW()
                RETURNING id, track, focus_topics, depth_level, topic_depths,
                          (preference_embedding IS NOT NULL) AS has_pref,
                          created_at, updated_at
                """,
                (
                    profile_id,
                    payload.track,
                    payload.focus_topics,
                    payload.depth_level,
                    cold_start_vec,
                ),
            )
            row = cur.fetchone()
            conn.commit()

    return ProfileResponse(
        profile_id=row["id"],
        track=row["track"],
        focus_topics=row["focus_topics"],
        depth_level=row["depth_level"],
        topic_depths=row["topic_depths"] or {},
        has_preference_embedding=bool(row["has_pref"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


@app.get("/api/v1/profiles/me", response_model=ProfileResponse)
def get_my_profile(
    x_profile_id: Optional[str] = Header(default=None, alias="X-Profile-Id"),
) -> ProfileResponse:
    profile_id = _parse_profile_id(x_profile_id)
    if profile_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Profile-Id header is required.",
        )

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, track, focus_topics, depth_level, topic_depths,
                       (preference_embedding IS NOT NULL) AS has_pref,
                       created_at, updated_at
                FROM user_profiles
                WHERE id = %s
                """,
                (profile_id,),
            )
            row = cur.fetchone()

    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")

    return ProfileResponse(
        profile_id=row["id"],
        track=row["track"],
        focus_topics=row["focus_topics"],
        depth_level=row["depth_level"],
        topic_depths=row["topic_depths"] or {},
        has_preference_embedding=bool(row["has_pref"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


@app.get("/api/v1/profiles/skill-radar", response_model=SkillRadarResponse)
def skill_radar(
    x_profile_id: Optional[str] = Header(default=None, alias="X-Profile-Id"),
) -> SkillRadarResponse:
    profile_id = _parse_profile_id(x_profile_id)
    with get_conn() as conn:
        profile = _load_profile(conn, profile_id)
        data = get_skill_radar(conn, profile)
    return SkillRadarResponse(**data)


@app.get("/api/v1/feed", response_model=FeedResponse)
def get_feed(
    cursor: Optional[str] = Query(default=None),
    limit: int = Query(default=10, ge=1, le=30),
    track: Optional[TrackType] = Query(default=None),
    x_profile_id: Optional[str] = Header(default=None, alias="X-Profile-Id"),
) -> FeedResponse:
    profile_id = _parse_profile_id(x_profile_id)

    with get_conn() as conn:
        profile = _load_profile(conn, profile_id)
        effective_track: TrackType = track or (profile["track"] if profile else "ic")
        feed_data = get_ranked_feed(
            conn=conn,
            profile=profile,
            track=effective_track,
            cursor=cursor,
            limit=limit,
        )

    return FeedResponse(**feed_data)


@app.get("/api/v1/posts/{post_id}", response_model=PostResponse)
def fetch_single_post(
    post_id: UUID,
    x_profile_id: Optional[str] = Header(default=None, alias="X-Profile-Id"),
) -> PostResponse:
    profile_id = _parse_profile_id(x_profile_id)
    with get_conn() as conn:
        post = get_post_by_id(conn, post_id, profile_id)
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found.")
    return PostResponse(**post)


@app.get("/api/v1/posts/{post_id}/export.pdf")
async def export_post_pdf(post_id: UUID):
    """Exports all 1080x1350 carousel slides of a post as a crisp multi-page PDF."""
    with get_conn() as conn:
        post = get_post_by_id(conn, post_id, None)
    if post is None or not post["slides"]:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post or slides not found.")

    images: list[Image.Image] = []
    async with httpx.AsyncClient(timeout=20.0) as client:
        for slide in post["slides"]:
            url: str = slide["image_url"]
            raw_bytes: Optional[bytes] = None
            if url.startswith("/media/"):
                local_path = Path("/data/media") / url[len("/media/") :]
                if local_path.exists():
                    raw_bytes = local_path.read_bytes()
            if raw_bytes is None and url.startswith(("http://", "https://")):
                resp = await client.get(url)
                resp.raise_for_status()
                raw_bytes = resp.content
            if raw_bytes:
                img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
                images.append(img)

    if not images:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not load slide images.")

    buf = io.BytesIO()
    images[0].save(buf, format="PDF", save_all=True, append_images=images[1:], resolution=144.0)
    slug = re.sub(r"[^a-z0-9]+", "-", post["title"].lower()).strip("-")[:50] or str(post_id)
    filename = f"quarks-pulse-{post['track']}-{slug}.pdf"

    return Response(
        content=buf.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/v1/pulse/daily", response_model=DailyPulseResponse)
def daily_pulse(
    track: Optional[TrackType] = Query(default=None),
    x_profile_id: Optional[str] = Header(default=None, alias="X-Profile-Id"),
) -> DailyPulseResponse:
    profile_id = _parse_profile_id(x_profile_id)
    with get_conn() as conn:
        profile = _load_profile(conn, profile_id)
        effective_track: TrackType = track or (profile["track"] if profile else "ic")
        data = get_daily_pulse(conn, profile, effective_track)
    return DailyPulseResponse(**data)


@app.get("/api/v1/playbooks", response_model=PlaybooksListResponse)
def list_playbooks(
    track: Optional[TrackType] = Query(default=None),
    x_profile_id: Optional[str] = Header(default=None, alias="X-Profile-Id"),
) -> PlaybooksListResponse:
    profile_id = _parse_profile_id(x_profile_id)
    with get_conn() as conn:
        profile = _load_profile(conn, profile_id)
        effective_track: TrackType = track or (profile["track"] if profile else "ic")
        data = get_playbooks(conn, profile_id, effective_track)
    return PlaybooksListResponse(**data)


@app.get("/api/v1/llm/config", response_model=LLMConfigResponse)
async def get_llm_config() -> LLMConfigResponse:
    """Returns active LLM provider (Claude / OpenAI / Gemini), available models, and key status."""
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(f"{settings.worker_internal_url}/llm/config")
            resp.raise_for_status()
            return LLMConfigResponse(**resp.json())
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Content worker unavailable: {exc}",
        ) from exc


@app.put("/api/v1/llm/config", response_model=LLMConfigResponse)
async def update_llm_config(payload: LLMConfigUpdateRequest) -> LLMConfigResponse:
    """Updates active LLM provider, selected models, or runtime API keys."""
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.put(
                f"{settings.worker_internal_url}/llm/config",
                json=payload.model_dump(exclude_none=True),
            )
            if resp.status_code >= 400:
                detail = (
                    resp.json().get("detail")
                    if resp.headers.get("content-type", "").startswith("application/json")
                    else resp.text
                )
                raise HTTPException(status_code=resp.status_code, detail=detail)
            return LLMConfigResponse(**resp.json())
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Content worker unavailable: {exc}",
        ) from exc


@app.post("/api/v1/llm/test", response_model=LLMTestResponse)
async def test_llm_connection(payload: LLMTestRequest) -> LLMTestResponse:
    """Tests live connectivity against Claude, OpenAI, or Gemini."""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{settings.worker_internal_url}/llm/test",
                json=payload.model_dump(exclude_none=True),
            )
            if resp.status_code >= 400:
                detail = (
                    resp.json().get("detail")
                    if resp.headers.get("content-type", "").startswith("application/json")
                    else resp.text
                )
                raise HTTPException(status_code=resp.status_code, detail=detail)
            return LLMTestResponse(**resp.json())
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Content worker unavailable: {exc}",
        ) from exc


@app.post("/api/v1/studio/generate", response_model=StudioGenerateResponse)
async def studio_generate_from_url(
    payload: StudioGenerateRequest,
    x_profile_id: Optional[str] = Header(default=None, alias="X-Profile-Id"),
) -> StudioGenerateResponse:
    """Drop-Any-URL studio endpoint: builds IC + Leader visual decks on demand via worker."""
    profile_id = _parse_profile_id(x_profile_id)
    try:
        async with httpx.AsyncClient(timeout=180.0) as client:
            body: dict = {"url": payload.url, "topic": payload.topic}
            if payload.provider:
                body["provider"] = payload.provider
            if payload.model:
                body["model"] = payload.model
            resp = await client.post(
                f"{settings.worker_internal_url}/generate-url",
                json=body,
            )
            if resp.status_code >= 400:
                detail = resp.json().get("detail") if resp.headers.get("content-type", "").startswith("application/json") else resp.text
                raise HTTPException(status_code=resp.status_code, detail=detail)
            worker_result = resp.json()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Content worker unavailable: {exc}",
        ) from exc

    by_track = worker_result.get("by_track") or {}
    ic_post = None
    leader_post = None
    with get_conn() as conn:
        if by_track.get("ic"):
            ic_post = get_post_by_id(conn, UUID(by_track["ic"]), profile_id)
        if by_track.get("leader"):
            leader_post = get_post_by_id(conn, UUID(by_track["leader"]), profile_id)

    return StudioGenerateResponse(
        already_exists=bool(worker_result.get("already_exists", False)),
        engine=worker_result.get("engine"),
        ic_post=PostResponse(**ic_post) if ic_post else None,
        leader_post=PostResponse(**leader_post) if leader_post else None,
    )


@app.post("/api/v1/events/batch", response_model=EventBatchResponse)
def ingest_events_batch(
    payload: EventBatchRequest,
    x_profile_id: Optional[str] = Header(default=None, alias="X-Profile-Id"),
) -> EventBatchResponse:
    profile_id = _parse_profile_id(x_profile_id)
    if profile_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Profile-Id header is required.",
        )

    with get_conn() as conn:
        try:
            accepted, embedding_updated, depth_adjustments = apply_interaction_updates(
                conn=conn,
                profile_id=profile_id,
                events=payload.events,
            )
        except KeyError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Profile not found. Complete onboarding first.",
            ) from exc

    return EventBatchResponse(
        accepted=accepted,
        embedding_updated=embedding_updated,
        depth_adjustments=depth_adjustments,
    )


@app.get("/api/v1/bookmarks", response_model=BookmarksResponse)
def list_bookmarks(
    x_profile_id: Optional[str] = Header(default=None, alias="X-Profile-Id"),
) -> BookmarksResponse:
    profile_id = _parse_profile_id(x_profile_id)
    if profile_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Profile-Id header is required.",
        )

    with get_conn() as conn:
        items = get_bookmarked_posts(conn, profile_id)

    return BookmarksResponse(items=items, total=len(items))


@app.post("/api/v1/admin/ingest")
async def trigger_admin_ingest(
    payload: Optional[AdminIngestRequest] = None,
    x_admin_key: Optional[str] = Header(default=None, alias="X-Admin-Key"),
):
    if not x_admin_key or x_admin_key != settings.admin_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Admin-Key header.",
        )

    req = payload or AdminIngestRequest()
    try:
        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                f"{settings.worker_internal_url}/run",
                json=req.model_dump(),
                headers={"X-Admin-Key": settings.admin_api_key},
            )
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=f"Worker rejected request: {exc.response.text}",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to trigger content worker: {exc}",
        ) from exc
