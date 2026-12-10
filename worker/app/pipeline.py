import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from uuid import uuid4

import psycopg
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

from app.config import settings
from app.embeddings import generate_embedding
from app.enrichment import build_post_metadata
from app.ingestor import fetch_candidate_sources, hash_source_url, structure_dual_track_posts
from app.renderer import SlideRenderer
from app.seed_data import get_seed_posts
from app.storage import get_media_storage
from app.url_studio import build_dual_track_from_url

logger = logging.getLogger(__name__)


def _connect() -> psycopg.Connection:
    conn = psycopg.connect(settings.psycopg_dsn, row_factory=dict_row)
    register_vector(conn)
    return conn


def ensure_schema_migrations() -> None:
    """Safely applies backward-compatible schema additions to an existing local Postgres volume."""
    with _connect() as conn:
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
                            'impression',
                            'dwell',
                            'swipe_complete',
                            'save',
                            'unsave',
                            'click_source',
                            'depth_too_basic',
                            'depth_just_right',
                            'depth_too_deep',
                            'pulse_check_correct',
                            'pulse_check_wrong'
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


def _build_embedding_text(post: dict[str, Any]) -> str:
    parts = [
        post["title"],
        post["caption"],
        post["topic"],
        post["track"],
        " ".join(post.get("tags", [])),
    ]
    for slide in post.get("slides", []):
        if slide.get("headline"):
            parts.append(slide["headline"])
        if slide.get("subheadline"):
            parts.append(slide["subheadline"])
        if slide.get("heading"):
            parts.append(slide["heading"])
        if slide.get("bullets"):
            parts.extend(slide["bullets"])
        if slide.get("callout"):
            parts.append(slide["callout"])
    return "\n".join(p for p in parts if p)


def _persist_rendered_posts(posts: list[dict[str, Any]]) -> list[dict[str, str]]:
    if not posts:
        return []

    renderer = SlideRenderer()
    storage = get_media_storage()
    rendered_batch = renderer.render_batch(posts)

    inserted_refs: list[dict[str, str]] = []
    with _connect() as conn:
        with conn.cursor() as cur:
            for idx, post in enumerate(posts):
                url_hash = post.get("source_url_hash") or hash_source_url(post["source_url"])
                cur.execute(
                    "SELECT id FROM posts WHERE source_url_hash = %s AND track = %s",
                    (url_hash, post["track"]),
                )
                existing = cur.fetchone()
                if existing:
                    continue

                post_id = uuid4()
                slide_outputs = rendered_batch.get(idx, [])
                slide_rows: list[tuple[Any, int, str, str]] = []
                for slide_num, png_bytes, alt_text in slide_outputs:
                    key = f"posts/{post_id}/slide_{slide_num}.png"
                    image_url = storage.upload_png(key, png_bytes)
                    slide_rows.append((post_id, slide_num, image_url, alt_text))

                embed_text = _build_embedding_text(post)
                embedding = generate_embedding(embed_text)
                metadata = build_post_metadata(post)
                published_at = post.get("published_at") or datetime.now(timezone.utc)

                cur.execute(
                    """
                    INSERT INTO posts (
                        id, source_url, source_url_hash, source_title,
                        track, topic, depth_level, title, caption, tags,
                        slide_count, embedding, metadata, status, published_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, 'published', %s)
                    """,
                    (
                        post_id,
                        post["source_url"],
                        url_hash,
                        post["source_title"],
                        post["track"],
                        post["topic"],
                        int(post["depth_level"]),
                        post["title"][:180],
                        post["caption"],
                        post.get("tags", []),
                        len(slide_rows),
                        embedding,
                        json.dumps(metadata),
                        published_at,
                    ),
                )

                cur.executemany(
                    """
                    INSERT INTO post_slides (post_id, slide_number, image_url, alt_text)
                    VALUES (%s, %s, %s, %s)
                    """,
                    slide_rows,
                )
                inserted_refs.append({"id": str(post_id), "track": post["track"], "title": post["title"]})
        conn.commit()
    return inserted_refs


def backfill_missing_metadata() -> int:
    """Enriches any existing posts whose metadata JSONB is empty (safe idempotent backfill)."""
    ensure_schema_migrations()
    seed_lookup = {
        (hash_source_url(p["source_url"]), p["track"]): p for p in get_seed_posts()
    }
    updated = 0
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, source_url, source_url_hash, source_title, track, topic,
                       depth_level, title, caption, tags, metadata
                FROM posts
                WHERE metadata = '{}'::jsonb OR NOT (metadata ? 'toolkit')
                """
            )
            rows = cur.fetchall()
            for row in rows:
                seed_match = seed_lookup.get((row["source_url_hash"], row["track"]))
                source_obj = seed_match if seed_match else dict(row)
                enriched = build_post_metadata(source_obj)
                cur.execute(
                    "UPDATE posts SET metadata = %s::jsonb WHERE id = %s",
                    (json.dumps(enriched), row["id"]),
                )
                updated += 1
        conn.commit()
    if updated:
        logger.info("Backfilled rich utility metadata on %d existing posts.", updated)
    return updated


def get_published_post_count() -> int:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM posts WHERE status = 'published'")
            return int(cur.fetchone()["cnt"])


def seed_initial_posts(force: bool = False) -> dict[str, Any]:
    """Seeds curated dual-track posts rendered via Playwright and ensures rich metadata exists."""
    ensure_schema_migrations()
    existing = get_published_post_count()
    if existing > 0 and not force:
        backfilled = backfill_missing_metadata()
        logger.info("Skipping seed: %d published posts already exist (backfilled %d metadata).", existing, backfilled)
        return {
            "mode": "seed",
            "skipped": True,
            "existing_posts": existing,
            "inserted_posts": 0,
            "metadata_backfilled": backfilled,
        }

    seed_posts = get_seed_posts()
    now = datetime.now(timezone.utc)
    prepared: list[dict[str, Any]] = []
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT source_url_hash, track FROM posts")
            existing_pairs = {(r["source_url_hash"], r["track"]) for r in cur.fetchall()}

    for post in seed_posts:
        url_hash = hash_source_url(post["source_url"])
        if (url_hash, post["track"]) in existing_pairs:
            continue
        post_copy = dict(post)
        post_copy["source_url_hash"] = url_hash
        post_copy["published_at"] = now - timedelta(hours=3 * (len(prepared) // 2) + (len(prepared) % 2))
        prepared.append(post_copy)

    logger.info("Rendering and seeding %d curated dual-track carousel posts via Playwright...", len(prepared))
    inserted_refs = _persist_rendered_posts(prepared)
    backfilled = backfill_missing_metadata()
    logger.info("Seed complete: inserted %d posts, backfilled %d metadata.", len(inserted_refs), backfilled)
    return {
        "mode": "seed",
        "skipped": False,
        "inserted_posts": len(inserted_refs),
        "metadata_backfilled": backfilled,
        "total_published": get_published_post_count(),
    }


def generate_deck_from_url(
    url: str,
    topic_hint: Optional[str] = "auto",
    provider: Optional[str] = None,
    model: Optional[str] = None,
) -> dict[str, Any]:
    """
    Drop-Any-URL studio pipeline: fetches URL, builds dual-track IC + Leader decks
    with Toolkit, Cloud Translator, and 30s Pulse Check, renders 1080x1350 PNGs,
    and returns the resulting post IDs.
    """
    ensure_schema_migrations()
    url_hash = hash_source_url(url)

    # Check if this URL already exists in the catalog
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, track, title FROM posts WHERE source_url_hash = %s AND status = 'published'",
                (url_hash,),
            )
            existing = cur.fetchall()
            if existing:
                posts_out = [{"id": str(r["id"]), "track": r["track"], "title": r["title"]} for r in existing]
                return {
                    "already_exists": True,
                    "engine": "cached",
                    "posts": posts_out,
                    "by_track": {p["track"]: p["id"] for p in posts_out},
                }

    posts, engine = build_dual_track_from_url(
        url=url,
        topic_hint=topic_hint,
        provider=provider,
        model=model,
    )
    inserted_refs = _persist_rendered_posts(posts)
    return {
        "already_exists": False,
        "engine": engine,
        "posts": inserted_refs,
        "by_track": {p["track"]: p["id"] for p in inserted_refs},
    }


def run_ingestion_pipeline(
    max_sources: int | None = None,
    provider: Optional[str] = None,
    model: Optional[str] = None,
) -> dict[str, Any]:
    """Runs Pipeline 1 end-to-end: RSS/arXiv -> Active LLM (Claude/OpenAI/Gemini) -> Playwright PNG -> R2/Local -> pgvector."""
    ensure_schema_migrations()
    limit = max_sources or settings.max_new_sources_per_run

    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT DISTINCT source_url_hash FROM posts")
            existing_hashes = {row["source_url_hash"] for row in cur.fetchall()}

    sources = fetch_candidate_sources(existing_hashes=existing_hashes, max_sources=limit)
    if not sources:
        return {
            "mode": "ingest",
            "sources_fetched": 0,
            "inserted_posts": 0,
            "message": "No new unseen sources found.",
        }

    generated_posts: list[dict[str, Any]] = []
    errors: list[str] = []
    used_engine: Optional[str] = None

    for src in sources:
        try:
            dual_posts, engine = structure_dual_track_posts(src, provider=provider, model=model)
            used_engine = engine
            generated_posts.extend(dual_posts)
        except Exception as exc:
            logger.error("Error structuring source %s: %s", src.source_url, exc)
            errors.append(f"{src.source_title}: {exc}")

    inserted_refs = _persist_rendered_posts(generated_posts)
    return {
        "mode": "ingest",
        "engine": used_engine,
        "sources_fetched": len(sources),
        "generated_posts": len(generated_posts),
        "inserted_posts": len(inserted_refs),
        "errors": errors,
        "total_published": get_published_post_count(),
    }
