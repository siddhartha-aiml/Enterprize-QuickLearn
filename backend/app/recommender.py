import base64
import json
import math
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional
from uuid import UUID

import numpy as np
import psycopg

from app.schemas import InteractionEventIn

EMBEDDING_DIM = 768
RECENCY_LAMBDA = 0.05
SEEN_WINDOW_DAYS = 14
TRENDING_WINDOW_DAYS = 7

EMA_ALPHA: dict[str, float] = {
    "save": 0.15,
    "click_source": 0.15,
    "swipe_complete": 0.08,
    "pulse_check_correct": 0.06,
    "dwell": 0.04,
}

ALL_TOPICS_ORDER: list[tuple[str, str]] = [
    ("ai_engineering", "AI Eng"),
    ("data_engineering", "Data Eng"),
    ("system_design", "System Design"),
    ("ml_ds", "ML & DS"),
    ("applied_ai_research", "AI Research"),
    ("devops_mlops", "MLOps & AIOps"),
    ("cloud_platforms", "AWS·Azure·GCP"),
]

PLAYBOOK_DEFS: list[dict[str, Any]] = [
    {
        "id": "cut-cloud-ai-spend",
        "title": "Cut Cloud & AI Spend by 50%",
        "subtitle": "Practical FinOps across GPU autoscaling, prompt caching, NAT egress, Iceberg compaction, and Kafka tiered storage.",
        "estimated_minutes": 15,
        "accent_color": "#d6ecaa",
    },
    {
        "id": "production-rag-kit",
        "title": "Production RAG & LLMOps Starter Kit",
        "subtitle": "Hybrid retrieval + reranking, OpenTelemetry GenAI spans, GitOps canary rollouts, bounded agents, and distillation.",
        "estimated_minutes": 18,
        "accent_color": "#a9b5ef",
    },
    {
        "id": "zero-trust-multicloud",
        "title": "Zero-Trust Multi-Cloud DevOps",
        "subtitle": "OIDC Workload Identity across AWS/Azure/GCP, multi-cloud architecture, AIOps triage, and GitOps release safety.",
        "estimated_minutes": 16,
        "accent_color": "#a8dde3",
    },
    {
        "id": "staff-system-design",
        "title": "Staff Engineer System Design Prep",
        "subtitle": "Speculative decoding, FlashAttention-3, PagedAttention, global rate limiting, and zero-downtime Postgres partitioning.",
        "estimated_minutes": 15,
        "accent_color": "#d2c9f0",
    },
]


def normalize_vector(vec: np.ndarray) -> np.ndarray:
    arr = np.asarray(vec, dtype=np.float32)
    norm = float(np.linalg.norm(arr))
    if norm <= 1e-12:
        return arr
    return (arr / norm).astype(np.float32)


def compute_cold_start_embedding(
    conn: psycopg.Connection,
    track: str,
    focus_topics: list[str],
    depth_level: int,
) -> Optional[np.ndarray]:
    """Centroid (normalized mean) of the 20 most recent published posts matching onboarding selections."""
    queries = [
        (
            """
            SELECT embedding
            FROM posts
            WHERE status = 'published'
              AND track = %s
              AND topic = ANY(%s)
              AND depth_level = %s
            ORDER BY published_at DESC
            LIMIT 20
            """,
            (track, focus_topics, depth_level),
        ),
        (
            """
            SELECT embedding
            FROM posts
            WHERE status = 'published'
              AND track = %s
              AND topic = ANY(%s)
            ORDER BY published_at DESC
            LIMIT 20
            """,
            (track, focus_topics),
        ),
        (
            """
            SELECT embedding
            FROM posts
            WHERE status = 'published'
              AND track = %s
            ORDER BY published_at DESC
            LIMIT 20
            """,
            (track,),
        ),
        (
            """
            SELECT embedding
            FROM posts
            WHERE status = 'published'
            ORDER BY published_at DESC
            LIMIT 20
            """,
            (),
        ),
    ]

    with conn.cursor() as cur:
        for sql, params in queries:
            cur.execute(sql, params)
            rows = cur.fetchall()
            if rows:
                vectors = [np.asarray(row["embedding"], dtype=np.float32) for row in rows]
                centroid = np.mean(vectors, axis=0)
                return normalize_vector(centroid)
    return None


def _parse_cursor(cursor: Optional[str]) -> tuple[Optional[datetime], set[str]]:
    if not cursor:
        return None, set()

    if cursor.startswith("v1."):
        try:
            raw = cursor[3:]
            padded = raw + "=" * (-len(raw) % 4)
            payload = json.loads(base64.urlsafe_b64decode(padded.encode("utf-8")).decode("utf-8"))
            before_ts = (
                datetime.fromisoformat(payload["before_ts"])
                if payload.get("before_ts")
                else None
            )
            seen_ids = set(payload.get("seen_ids", []))
            return before_ts, seen_ids
        except Exception:
            return None, set()

    try:
        ts_str = cursor.replace("Z", "+00:00")
        return datetime.fromisoformat(ts_str), set()
    except Exception:
        return None, set()


def _encode_cursor(seen_ids: list[str], before_ts: Optional[datetime] = None) -> str:
    payload: dict[str, Any] = {
        "seen_ids": seen_ids[-200:],
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    if before_ts is not None:
        payload["before_ts"] = before_ts.isoformat()
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8")).decode("utf-8").rstrip("=")
    return f"v1.{encoded}"


def _interleave_buckets(
    core: list[dict[str, Any]],
    cross: list[dict[str, Any]],
    trending: list[dict[str, Any]],
    limit: int,
) -> list[dict[str, Any]]:
    pattern = ["core", "core", "cross", "core", "trending", "core", "core", "cross", "core", "trending"]
    queues = {
        "core": list(core),
        "cross": list(cross),
        "trending": list(trending),
    }
    result: list[dict[str, Any]] = []
    idx = 0
    while len(result) < limit and any(queues.values()):
        slot = pattern[idx % len(pattern)]
        idx += 1
        if queues[slot]:
            result.append(queues[slot].pop(0))
        else:
            for fallback in ("core", "cross", "trending"):
                if queues[fallback]:
                    result.append(queues[fallback].pop(0))
                    break
    return result


def _hydrate_posts(
    conn: psycopg.Connection,
    ordered_rows: list[dict[str, Any]],
    profile_id: Optional[UUID],
) -> list[dict[str, Any]]:
    if not ordered_rows:
        return []

    post_ids = [row["id"] for row in ordered_rows]
    slides_map: dict[UUID, list[dict[str, Any]]] = {pid: [] for pid in post_ids}
    saved_ids: set[UUID] = set()
    depth_feedback_map: dict[UUID, str] = {}
    twin_map: dict[UUID, UUID] = {}
    meta_map: dict[UUID, dict[str, Any]] = {}

    with conn.cursor() as cur:
        # Slides
        cur.execute(
            """
            SELECT id, post_id, slide_number, image_url, alt_text
            FROM post_slides
            WHERE post_id = ANY(%s)
            ORDER BY slide_number ASC
            """,
            (post_ids,),
        )
        for slide in cur.fetchall():
            slides_map[slide["post_id"]].append(
                {
                    "id": slide["id"],
                    "slide_number": slide["slide_number"],
                    "image_url": slide["image_url"],
                    "alt_text": slide["alt_text"],
                }
            )

        # Twin opposite-track post IDs + metadata
        cur.execute(
            """
            SELECT p.id, p.metadata, twin.id AS twin_id
            FROM posts p
            LEFT JOIN posts twin
              ON twin.source_url_hash = p.source_url_hash
             AND twin.track <> p.track
             AND twin.status = 'published'
            WHERE p.id = ANY(%s)
            """,
            (post_ids,),
        )
        for r in cur.fetchall():
            meta_map[r["id"]] = r["metadata"] or {}
            if r["twin_id"] is not None:
                twin_map[r["id"]] = r["twin_id"]

        if profile_id is not None:
            cur.execute(
                """
                SELECT DISTINCT ON (post_id) post_id, event_type
                FROM interactions
                WHERE profile_id = %s
                  AND post_id = ANY(%s)
                  AND event_type IN ('save', 'unsave')
                ORDER BY post_id, created_at DESC, id DESC
                """,
                (profile_id, post_ids),
            )
            for row in cur.fetchall():
                if row["event_type"] == "save":
                    saved_ids.add(row["post_id"])

            cur.execute(
                """
                SELECT DISTINCT ON (post_id) post_id, event_type
                FROM interactions
                WHERE profile_id = %s
                  AND post_id = ANY(%s)
                  AND event_type IN ('depth_too_basic', 'depth_just_right', 'depth_too_deep')
                ORDER BY post_id, created_at DESC, id DESC
                """,
                (profile_id, post_ids),
            )
            for row in cur.fetchall():
                depth_feedback_map[row["post_id"]] = row["event_type"]

    hydrated: list[dict[str, Any]] = []
    for row in ordered_rows:
        pid = row["id"]
        hydrated.append(
            {
                "id": pid,
                "source_url": row["source_url"],
                "source_title": row["source_title"],
                "track": row["track"],
                "topic": row["topic"],
                "depth_level": row["depth_level"],
                "title": row["title"],
                "caption": row["caption"],
                "tags": row["tags"] or [],
                "slide_count": row["slide_count"],
                "published_at": row["published_at"],
                "slides": slides_map.get(pid, []),
                "is_saved": pid in saved_ids,
                "user_depth_feedback": depth_feedback_map.get(pid),
                "feed_bucket": row.get("feed_bucket", "core"),
                "score": round(float(row["score"]), 4) if row.get("score") is not None else None,
                "twin_post_id": twin_map.get(pid),
                "metadata": meta_map.get(pid, row.get("metadata") or {}),
            }
        )
    return hydrated


def get_post_by_id(
    conn: psycopg.Connection,
    post_id: UUID,
    profile_id: Optional[UUID] = None,
) -> Optional[dict[str, Any]]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, source_url, source_title, track, topic, depth_level,
                   title, caption, tags, slide_count, published_at, metadata
            FROM posts
            WHERE id = %s AND status = 'published'
            """,
            (post_id,),
        )
        row = cur.fetchone()
    if row is None:
        return None
    return _hydrate_posts(conn, [row], profile_id)[0]


def _compute_post_score(cosine_sim: float, published_at: datetime, now: datetime) -> float:
    age_days = max(0.0, (now - published_at).total_seconds() / 86400.0)
    recency = math.exp(-RECENCY_LAMBDA * age_days)
    return 0.70 * cosine_sim + 0.30 * recency


def get_ranked_feed(
    conn: psycopg.Connection,
    profile: Optional[dict[str, Any]],
    track: str,
    cursor: Optional[str],
    limit: int = 10,
) -> dict[str, Any]:
    before_ts, cursor_seen_ids = _parse_cursor(cursor)
    profile_id: Optional[UUID] = profile["id"] if profile else None
    focus_topics: list[str] = (
        list(profile["focus_topics"])
        if profile and profile.get("focus_topics")
        else ["ai_engineering", "data_engineering", "system_design"]
    )
    default_depth: int = int(profile["depth_level"]) if profile else 2
    topic_depths: dict[str, int] = dict(profile.get("topic_depths") or {}) if profile else {}

    pref_vec: Optional[np.ndarray] = None
    if profile and profile.get("preference_embedding") is not None:
        pref_vec = normalize_vector(np.asarray(profile["preference_embedding"], dtype=np.float32))
    else:
        pref_vec = compute_cold_start_embedding(conn, track, focus_topics, default_depth)

    recently_seen_ids: set[str] = set(cursor_seen_ids)
    if profile_id is not None:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT DISTINCT post_id::text AS pid
                FROM interactions
                WHERE profile_id = %s
                  AND created_at >= NOW() - (%s * INTERVAL '1 day')
                """,
                (profile_id, SEEN_WINDOW_DAYS),
            )
            for r in cur.fetchall():
                recently_seen_ids.add(r["pid"])

    def _fetch_candidates(exclude_ids: set[str]) -> list[dict[str, Any]]:
        exclude_list = list(exclude_ids)
        with conn.cursor() as cur:
            if pref_vec is not None:
                cur.execute(
                    """
                    SELECT
                        p.id,
                        p.source_url,
                        p.source_title,
                        p.track,
                        p.topic,
                        p.depth_level,
                        p.title,
                        p.caption,
                        p.tags,
                        p.slide_count,
                        p.published_at,
                        p.metadata,
                        (1.0 - (p.embedding <=> %s)) AS cosine_sim
                    FROM posts p
                    WHERE p.status = 'published'
                      AND p.track = %s
                      AND (%s::timestamptz IS NULL OR p.published_at < %s::timestamptz)
                      AND (cardinality(%s::text[]) = 0 OR NOT (p.id::text = ANY(%s::text[])))
                    ORDER BY p.embedding <=> %s ASC
                    LIMIT 150
                    """,
                    (pref_vec, track, before_ts, before_ts, exclude_list, exclude_list, pref_vec),
                )
            else:
                cur.execute(
                    """
                    SELECT
                        p.id,
                        p.source_url,
                        p.source_title,
                        p.track,
                        p.topic,
                        p.depth_level,
                        p.title,
                        p.caption,
                        p.tags,
                        p.slide_count,
                        p.published_at,
                        p.metadata,
                        0.5::double precision AS cosine_sim
                    FROM posts p
                    WHERE p.status = 'published'
                      AND p.track = %s
                      AND (%s::timestamptz IS NULL OR p.published_at < %s::timestamptz)
                      AND (cardinality(%s::text[]) = 0 OR NOT (p.id::text = ANY(%s::text[])))
                    ORDER BY p.published_at DESC
                    LIMIT 150
                    """,
                    (track, before_ts, before_ts, exclude_list, exclude_list),
                )
            return list(cur.fetchall())

    candidates = _fetch_candidates(recently_seen_ids)

    using_fallback_replay = False
    if len(candidates) < limit and cursor is None:
        # Gently include seen posts on initial page if the unseen pool is smaller than the page size
        all_candidates = _fetch_candidates(set())
        unseen_ids = {c["id"] for c in candidates}
        candidates = candidates + [c for c in all_candidates if c["id"] not in unseen_ids]
        using_fallback_replay = True

    trending_rates: dict[UUID, float] = {}
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                post_id,
                (
                    COUNT(*) FILTER (WHERE event_type IN ('save', 'swipe_complete'))::double precision + 0.5
                ) / (
                    COUNT(*) FILTER (WHERE event_type = 'impression')::double precision + 5.0
                ) AS engage_rate
            FROM interactions
            WHERE created_at >= NOW() - (%s * INTERVAL '1 day')
            GROUP BY post_id
            """,
            (TRENDING_WINDOW_DAYS,),
        )
        for row in cur.fetchall():
            trending_rates[row["post_id"]] = float(row["engage_rate"])

    now = datetime.now(timezone.utc)
    focus_set = set(focus_topics)

    core_quota = max(1, round(limit * 0.60))
    trending_quota = max(1, round(limit * 0.15)) if limit >= 3 else 0
    cross_quota = max(0, limit - core_quota - trending_quota)

    selected_ids: set[UUID] = set()

    core_exact: list[dict[str, Any]] = []
    core_relaxed: list[dict[str, Any]] = []
    for cand in candidates:
        if cand["topic"] not in focus_set:
            continue
        target_depth = int(topic_depths.get(cand["topic"], default_depth))
        sim = float(cand["cosine_sim"])
        score = _compute_post_score(sim, cand["published_at"], now)
        enriched = {**cand, "score": score, "feed_bucket": "core"}
        if cand["depth_level"] == target_depth:
            core_exact.append(enriched)
        else:
            depth_penalty = 0.08 * abs(cand["depth_level"] - target_depth)
            enriched["score"] = score - depth_penalty
            core_relaxed.append(enriched)

    core_exact.sort(key=lambda r: r["score"], reverse=True)
    core_relaxed.sort(key=lambda r: r["score"], reverse=True)

    core_selected: list[dict[str, Any]] = []
    for item in core_exact + core_relaxed:
        if len(core_selected) >= core_quota:
            break
        core_selected.append(item)
        selected_ids.add(item["id"])

    cross_pool: list[dict[str, Any]] = []
    for cand in candidates:
        if cand["id"] in selected_ids or cand["topic"] in focus_set:
            continue
        cross_pool.append({**cand, "score": float(cand["cosine_sim"]), "feed_bucket": "cross_skill"})

    cross_pool.sort(key=lambda r: r["score"], reverse=True)
    cross_selected: list[dict[str, Any]] = []
    for item in cross_pool:
        if len(cross_selected) >= cross_quota:
            break
        cross_selected.append(item)
        selected_ids.add(item["id"])

    trending_pool: list[dict[str, Any]] = []
    for cand in candidates:
        if cand["id"] in selected_ids:
            continue
        rate = trending_rates.get(cand["id"], 0.1)
        age_days = max(0.0, (now - cand["published_at"]).total_seconds() / 86400.0)
        recency = math.exp(-RECENCY_LAMBDA * age_days)
        trending_score = rate + 0.15 * recency
        trending_pool.append({**cand, "score": trending_score, "feed_bucket": "trending"})

    trending_pool.sort(key=lambda r: r["score"], reverse=True)
    trending_selected: list[dict[str, Any]] = []
    for item in trending_pool:
        if len(trending_selected) >= trending_quota:
            break
        trending_selected.append(item)
        selected_ids.add(item["id"])

    combined = _interleave_buckets(core_selected, cross_selected, trending_selected, limit)

    if len(combined) < limit:
        remaining = [c for c in candidates if c["id"] not in selected_ids]
        remaining.sort(
            key=lambda c: _compute_post_score(float(c["cosine_sim"]), c["published_at"], now),
            reverse=True,
        )
        for cand in remaining:
            if len(combined) >= limit:
                break
            combined.append(
                {
                    **cand,
                    "score": _compute_post_score(float(cand["cosine_sim"]), cand["published_at"], now),
                    "feed_bucket": "core" if cand["topic"] in focus_set else "cross_skill",
                }
            )
            selected_ids.add(cand["id"])

    hydrated = _hydrate_posts(conn, combined, profile_id)
    has_more = len(candidates) > len(combined)

    if has_more:
        base_seen = set() if using_fallback_replay else set(cursor_seen_ids)
        next_seen = list(base_seen | {str(item["id"]) for item in hydrated})
        next_cursor = _encode_cursor(next_seen, before_ts)
    else:
        next_cursor = None

    return {
        "items": hydrated,
        "next_cursor": next_cursor,
        "has_more": has_more,
        "track": track,
        "total_returned": len(hydrated),
    }


def apply_interaction_updates(
    conn: psycopg.Connection,
    profile_id: UUID,
    events: list[InteractionEventIn],
) -> tuple[int, bool, dict[str, int]]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, track, focus_topics, depth_level, topic_depths, preference_embedding
            FROM user_profiles
            WHERE id = %s
            FOR UPDATE
            """,
            (profile_id,),
        )
        profile = cur.fetchone()
        if profile is None:
            raise KeyError("Profile not found")

        post_ids = list({e.post_id for e in events})
        cur.execute(
            """
            SELECT id, topic, depth_level, embedding
            FROM posts
            WHERE id = ANY(%s)
            """,
            (post_ids,),
        )
        posts_map = {row["id"]: row for row in cur.fetchall()}

        valid_events = [e for e in events if e.post_id in posts_map]
        if not valid_events:
            return 0, False, {}

        cur.executemany(
            """
            INSERT INTO interactions (profile_id, post_id, event_type, value_numeric)
            VALUES (%s, %s, %s, %s)
            """,
            [(profile_id, e.post_id, e.event_type, e.value_numeric) for e in valid_events],
        )

        current_vec: Optional[np.ndarray] = (
            normalize_vector(np.asarray(profile["preference_embedding"], dtype=np.float32))
            if profile["preference_embedding"] is not None
            else None
        )
        embedding_updated = False
        topic_depths: dict[str, int] = dict(profile.get("topic_depths") or {})
        default_depth = int(profile["depth_level"])
        depth_adjustments: dict[str, int] = {}

        for event in valid_events:
            post = posts_map[event.post_id]
            post_vec = normalize_vector(np.asarray(post["embedding"], dtype=np.float32))

            alpha = 0.0
            if event.event_type in ("save", "click_source", "swipe_complete", "pulse_check_correct"):
                alpha = EMA_ALPHA[event.event_type]
            elif event.event_type == "dwell" and event.value_numeric is not None and event.value_numeric > 10000:
                alpha = EMA_ALPHA["dwell"]

            if alpha > 0.0:
                if current_vec is None:
                    current_vec = post_vec
                else:
                    current_vec = normalize_vector((1.0 - alpha) * current_vec + alpha * post_vec)
                embedding_updated = True

            if event.event_type == "depth_too_basic":
                topic = post["topic"]
                cur_depth = int(topic_depths.get(topic, default_depth))
                new_depth = min(3, cur_depth + 1)
                topic_depths[topic] = new_depth
                depth_adjustments[topic] = new_depth
            elif event.event_type == "depth_too_deep":
                topic = post["topic"]
                cur_depth = int(topic_depths.get(topic, default_depth))
                new_depth = max(1, cur_depth - 1)
                topic_depths[topic] = new_depth
                depth_adjustments[topic] = new_depth

        if embedding_updated or depth_adjustments:
            cur.execute(
                """
                UPDATE user_profiles
                SET preference_embedding = COALESCE(%s, preference_embedding),
                    topic_depths = %s::jsonb,
                    updated_at = NOW()
                WHERE id = %s
                """,
                (
                    current_vec if embedding_updated else None,
                    json.dumps(topic_depths),
                    profile_id,
                ),
            )

        conn.commit()
        return len(valid_events), embedding_updated, depth_adjustments


def get_bookmarked_posts(conn: psycopg.Connection, profile_id: UUID) -> list[dict[str, Any]]:
    with conn.cursor() as cur:
        cur.execute(
            """
            WITH latest_saves AS (
                SELECT DISTINCT ON (post_id) post_id, event_type, created_at
                FROM interactions
                WHERE profile_id = %s
                  AND event_type IN ('save', 'unsave')
                ORDER BY post_id, created_at DESC, id DESC
            )
            SELECT
                p.id,
                p.source_url,
                p.source_title,
                p.track,
                p.topic,
                p.depth_level,
                p.title,
                p.caption,
                p.tags,
                p.slide_count,
                p.published_at,
                p.metadata
            FROM latest_saves ls
            JOIN posts p ON p.id = ls.post_id
            WHERE ls.event_type = 'save'
              AND p.status = 'published'
            ORDER BY ls.created_at DESC
            """,
            (profile_id,),
        )
        rows = list(cur.fetchall())

    return _hydrate_posts(conn, rows, profile_id)


def _compute_streak_days(conn: psycopg.Connection, profile_id: Optional[UUID]) -> int:
    if profile_id is None:
        return 0
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT DISTINCT (created_at AT TIME ZONE 'UTC')::date AS active_day
            FROM interactions
            WHERE profile_id = %s
              AND event_type IN ('swipe_complete', 'save', 'pulse_check_correct', 'pulse_check_wrong', 'dwell')
            ORDER BY active_day DESC
            LIMIT 60
            """,
            (profile_id,),
        )
        days = [row["active_day"] for row in cur.fetchall()]
    if not days:
        return 0

    today = datetime.now(timezone.utc).date()
    streak = 0
    cursor_day = today if days[0] == today else (today - timedelta(days=1) if days[0] == today - timedelta(days=1) else None)
    if cursor_day is None:
        return 0
    day_set = set(days)
    while cursor_day in day_set:
        streak += 1
        cursor_day -= timedelta(days=1)
    return streak


def get_daily_pulse(
    conn: psycopg.Connection,
    profile: Optional[dict[str, Any]],
    track: str,
) -> dict[str, Any]:
    """Curated 5-minute daily ritual: 3 Core + 1 Cross-Skill + 1 Trending."""
    profile_id: Optional[UUID] = profile["id"] if profile else None
    feed = get_ranked_feed(conn=conn, profile=profile, track=track, cursor=None, limit=5)
    items = feed["items"]
    item_ids = [item["id"] for item in items]

    completed_ids: list[UUID] = []
    if profile_id is not None and item_ids:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT DISTINCT post_id
                FROM interactions
                WHERE profile_id = %s
                  AND post_id = ANY(%s)
                  AND (
                      event_type IN ('swipe_complete', 'pulse_check_correct', 'pulse_check_wrong', 'save')
                      OR (event_type = 'dwell' AND COALESCE(value_numeric, 0) >= 8000)
                  )
                """,
                (profile_id, item_ids),
            )
            completed_ids = [r["post_id"] for r in cur.fetchall()]

    return {
        "date": date.today().isoformat(),
        "track": track,
        "items": items,
        "completed_ids": completed_ids,
        "completed_count": len(completed_ids),
        "total_count": len(items),
        "streak_days": _compute_streak_days(conn, profile_id),
        "estimated_minutes": max(3, len(items)),
    }


def get_skill_radar(
    conn: psycopg.Connection,
    profile: Optional[dict[str, Any]],
) -> dict[str, Any]:
    """Computes a 7-axis T-Shaped Skill Radar from profile depths + real interactions."""
    profile_id: Optional[UUID] = profile["id"] if profile else None
    track = profile["track"] if profile else "ic"
    default_depth = int(profile["depth_level"]) if profile else 2
    focus_set = set(profile["focus_topics"]) if profile and profile.get("focus_topics") else {
        "ai_engineering",
        "data_engineering",
        "system_design",
    }
    topic_depths: dict[str, int] = dict(profile.get("topic_depths") or {}) if profile else {}

    stats_by_topic: dict[str, dict[str, int]] = {
        t: {"completed": 0, "saves": 0, "quiz_correct": 0, "quiz_total": 0}
        for t, _ in ALL_TOPICS_ORDER
    }
    total_saved = 0

    if profile_id is not None:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    p.topic,
                    COUNT(DISTINCT CASE WHEN i.event_type IN ('swipe_complete', 'pulse_check_correct', 'save') THEN i.post_id END) AS completed,
                    COUNT(DISTINCT CASE WHEN i.event_type = 'save' THEN i.post_id END) AS saves,
                    COUNT(*) FILTER (WHERE i.event_type = 'pulse_check_correct') AS quiz_correct,
                    COUNT(*) FILTER (WHERE i.event_type IN ('pulse_check_correct', 'pulse_check_wrong')) AS quiz_total
                FROM interactions i
                JOIN posts p ON p.id = i.post_id
                WHERE i.profile_id = %s
                GROUP BY p.topic
                """,
                (profile_id,),
            )
            for row in cur.fetchall():
                t = row["topic"]
                if t in stats_by_topic:
                    stats_by_topic[t] = {
                        "completed": int(row["completed"] or 0),
                        "saves": int(row["saves"] or 0),
                        "quiz_correct": int(row["quiz_correct"] or 0),
                        "quiz_total": int(row["quiz_total"] or 0),
                    }

        total_saved = len(get_bookmarked_posts(conn, profile_id))

    topics_out: list[dict[str, Any]] = []
    total_completed = 0
    total_quiz_correct = 0
    total_quiz_attempts = 0

    for topic_id, label in ALL_TOPICS_ORDER:
        st = stats_by_topic[topic_id]
        eff_depth = int(topic_depths.get(topic_id, default_depth))
        is_focus = topic_id in focus_set

        # Base readiness from calibrated depth + focus + live interaction mastery
        base = 22 + (eff_depth - 1) * 14 + (10 if is_focus else 0)
        activity_boost = min(40, st["completed"] * 12 + st["quiz_correct"] * 10 + st["saves"] * 4)
        score = min(100, base + activity_boost)

        total_completed += st["completed"]
        total_quiz_correct += st["quiz_correct"]
        total_quiz_attempts += st["quiz_total"]

        topics_out.append(
            {
                "topic": topic_id,
                "label": label,
                "depth_level": eff_depth,
                "score": score,
                "decks_completed": st["completed"],
                "saves": st["saves"],
                "quiz_correct": st["quiz_correct"],
                "quiz_total": st["quiz_total"],
                "is_focus": is_focus,
            }
        )

    quiz_accuracy = (
        round((total_quiz_correct / total_quiz_attempts) * 100)
        if total_quiz_attempts > 0
        else None
    )

    return {
        "profile_id": profile_id,
        "track": track,
        "streak_days": _compute_streak_days(conn, profile_id),
        "total_decks_completed": total_completed,
        "total_saved": total_saved,
        "quiz_accuracy": quiz_accuracy,
        "topics": topics_out,
    }


def get_playbooks(
    conn: psycopg.Connection,
    profile_id: Optional[UUID],
    track: str,
) -> dict[str, Any]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, source_url, source_title, track, topic, depth_level,
                   title, caption, tags, slide_count, published_at, metadata
            FROM posts
            WHERE status = 'published'
              AND track = %s
            ORDER BY published_at DESC
            """,
            (track,),
        )
        rows = list(cur.fetchall())

    hydrated_all = _hydrate_posts(conn, rows, profile_id)
    playbooks_out: list[dict[str, Any]] = []

    for pb in PLAYBOOK_DEFS:
        pb_id = pb["id"]
        matching = [
            post
            for post in hydrated_all
            if pb_id in (post.get("metadata", {}).get("playbooks") or [])
        ]
        playbooks_out.append(
            {
                "id": pb_id,
                "title": pb["title"],
                "subtitle": pb["subtitle"],
                "estimated_minutes": pb["estimated_minutes"],
                "accent_color": pb["accent_color"],
                "items": matching,
            }
        )

    return {"track": track, "playbooks": playbooks_out}
