import hashlib
import json
import logging
from pathlib import Path
from typing import Literal, Optional

import feedparser
import httpx
from bs4 import BeautifulSoup
from pydantic import BaseModel, Field

from app.config import settings

logger = logging.getLogger(__name__)

VALID_TOPICS = {
    "data_engineering",
    "ml_ds",
    "ai_engineering",
    "applied_ai_research",
    "system_design",
    "devops_mlops",
    "cloud_platforms",
}


class RawSourceItem(BaseModel):
    source_url: str
    source_url_hash: str
    source_title: str
    source_name: str
    default_topic: str
    content: str


class GeneratedSlide(BaseModel):
    slide_number: int = Field(ge=1, le=6)
    type: Literal["cover", "content", "takeaway"]
    headline: Optional[str] = None
    subheadline: Optional[str] = None
    heading: Optional[str] = None
    bullets: list[str] = Field(default_factory=list)
    code_snippet: Optional[str] = None
    callout: Optional[str] = None


class GeneratedCarouselPost(BaseModel):
    track: Literal["ic", "leader"]
    topic: Literal[
        "data_engineering",
        "ml_ds",
        "ai_engineering",
        "applied_ai_research",
        "system_design",
        "devops_mlops",
        "cloud_platforms",
    ]
    depth_level: int = Field(ge=1, le=3)
    title: str = Field(max_length=180)
    caption: str
    tags: list[str] = Field(default_factory=list)
    slides: list[GeneratedSlide] = Field(min_length=4, max_length=6)


class DualTrackBundle(BaseModel):
    posts: list[GeneratedCarouselPost] = Field(min_length=1, max_length=2)


def hash_source_url(url: str) -> str:
    return hashlib.sha256(url.strip().encode("utf-8")).hexdigest()


def _clean_html(raw_html: str) -> str:
    soup = BeautifulSoup(raw_html or "", "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    text = " ".join(soup.get_text(" ").split())
    return text[:6000]


def fetch_candidate_sources(
    existing_hashes: set[str],
    max_sources: int = 5,
    config_path: str | Path = "/app/config/sources.json",
) -> list[RawSourceItem]:
    """Fetches new articles/papers from arXiv API and Engineering Blogs, skipping already ingested URLs."""
    cfg = json.loads(Path(config_path).read_text(encoding="utf-8"))
    candidates: list[RawSourceItem] = []

    with httpx.Client(timeout=20.0, follow_redirects=True, headers={"User-Agent": "QuarksPulseBot/1.0"}) as client:
        # 1. arXiv API feeds
        for feed_cfg in cfg.get("arxiv", []):
            if len(candidates) >= max_sources:
                break
            try:
                resp = client.get(feed_cfg["url"])
                resp.raise_for_status()
                parsed = feedparser.parse(resp.text)
                keywords = [k.lower() for k in feed_cfg.get("keywords", [])]
                for entry in parsed.entries:
                    if len(candidates) >= max_sources:
                        break
                    url = getattr(entry, "link", "").strip()
                    title = " ".join(getattr(entry, "title", "").split())
                    summary = _clean_html(getattr(entry, "summary", ""))
                    if not url or not title:
                        continue
                    url_hash = hash_source_url(url)
                    if url_hash in existing_hashes:
                        continue
                    haystack = f"{title} {summary}".lower()
                    if keywords and not any(kw in haystack for kw in keywords):
                        continue
                    existing_hashes.add(url_hash)
                    candidates.append(
                        RawSourceItem(
                            source_url=url,
                            source_url_hash=url_hash,
                            source_title=title[:220],
                            source_name=feed_cfg["name"],
                            default_topic=feed_cfg.get("default_topic", "applied_ai_research"),
                            content=summary,
                        )
                    )
            except Exception as exc:
                logger.warning("Failed fetching arXiv feed %s: %s", feed_cfg.get("name"), exc)

        # 2. Engineering Blogs RSS feeds
        for blog_cfg in cfg.get("rss_blogs", []):
            if len(candidates) >= max_sources:
                break
            try:
                resp = client.get(blog_cfg["url"])
                resp.raise_for_status()
                parsed = feedparser.parse(resp.text)
                for entry in parsed.entries[:4]:
                    if len(candidates) >= max_sources:
                        break
                    url = getattr(entry, "link", "").strip()
                    title = " ".join(getattr(entry, "title", "").split())
                    if not url or not title:
                        continue
                    url_hash = hash_source_url(url)
                    if url_hash in existing_hashes:
                        continue

                    body = ""
                    if hasattr(entry, "content") and entry.content:
                        body = _clean_html(entry.content[0].get("value", ""))
                    if len(body) < 400:
                        body = _clean_html(getattr(entry, "summary", ""))

                    existing_hashes.add(url_hash)
                    candidates.append(
                        RawSourceItem(
                            source_url=url,
                            source_url_hash=url_hash,
                            source_title=title[:220],
                            source_name=blog_cfg["name"],
                            default_topic=blog_cfg.get("default_topic", "system_design"),
                            content=body or title,
                        )
                    )
            except Exception as exc:
                logger.warning("Failed fetching RSS feed %s: %s", blog_cfg.get("name"), exc)

    return candidates


def structure_dual_track_posts(source: RawSourceItem) -> list[dict]:
    """
    Sends extracted article/paper text to Gemini 2.5 Flash with Structured JSON Output
    to generate two tailored carousel posts (one `ic` technical deep dive, one `leader` executive brief).
    """
    if not settings.gemini_api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not configured. Add GEMINI_API_KEY in .env to run live LLM ingestion, "
            "or use mode='seed' to render the curated local dataset."
        )

    from google import genai
    from google.genai import types

    prompt = f"""
You are the chief technical editor for Quarks Pulse, a dual-track AI & Data learning feed.
Transform the source article below into TWO crisp 5-slide Instagram-style carousel posts:
1. track="ic": Deep technical breakdown for Individual Contributors (architecture mechanics, trade-offs, benchmarks, optional short pseudo-code/SQL/config snippet under 6 lines).
2. track="leader": Strategic executive brief for Engineering & AI Leaders (business ROI, build-vs-buy, risk/governance, team adoption roadmap, concrete metric callout).

Rules:
- Choose the single best topic from: data_engineering, ml_ds, ai_engineering, applied_ai_research, system_design, devops_mlops, cloud_platforms (hint: {source.default_topic}).
- depth_level: 1 (Foundational), 2 (Practitioner), or 3 (Advanced).
- Each post must have 5 slides:
  - Slide 1: type="cover" with punchy headline (<= 65 chars) and subheadline (<= 115 chars).
  - Slides 2-4: type="content" with heading (<= 55 chars), 2-3 crisp bullets (each <= 110 chars), and optional callout or code_snippet (for ic).
  - Slide 5: type="takeaway" with heading and 3 actionable bullets.
- Keep copy tight and scannable so it fits cleanly on 1080x1350 visual slides.
- tags: 3-4 lowercase hyphenated tags without '#'.

Source Name: {source.source_name}
Title: {source.source_title}
URL: {source.source_url}

Content:
{source.content}
""".strip()

    client = genai.Client(api_key=settings.gemini_api_key)
    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=DualTrackBundle,
            temperature=0.3,
        ),
    )

    bundle = DualTrackBundle.model_validate_json(response.text)
    posts: list[dict] = []
    for post in bundle.posts:
        data = post.model_dump()
        data["source_url"] = source.source_url
        data["source_url_hash"] = source.source_url_hash
        data["source_title"] = source.source_title
        posts.append(data)
    return posts
