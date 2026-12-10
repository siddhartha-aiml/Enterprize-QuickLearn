import logging
import re
from typing import Any, Optional
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from app.enrichment import build_post_metadata
from app.ingestor import RawSourceItem, hash_source_url, structure_dual_track_posts
from app.llm_client import is_provider_configured

logger = logging.getLogger(__name__)

TOPIC_KEYWORDS: dict[str, list[str]] = {
    "cloud_platforms": ["aws", "azure", "gcp", "google cloud", "bedrock", "vertex", "sagemaker", "eks", "aks", "gke", "finops", "iam", "oidc", "s3", "bigquery"],
    "devops_mlops": ["kubernetes", "k8s", "devops", "mlops", "aiops", "llmops", "gitops", "argo", "terraform", "ci/cd", "canary", "opentelemetry", "prometheus", "incident", "sre", "docker"],
    "data_engineering": ["iceberg", "lakehouse", "spark", "kafka", "dbt", "parquet", "delta", "warehouse", "pipeline", "streaming", "etl", "snowflake", "databricks"],
    "ml_ds": ["feature store", "fine-tuning", "lora", "distillation", "xgboost", "classification", "regression", "mlflow", "drift", "training"],
    "applied_ai_research": ["arxiv", "transformer", "attention", "flashattention", "diffusion", "benchmark", "theorem", "scaling law", "ablation", "pretraining"],
    "system_design": ["distributed", "postgres", "postgresql", "redis", "sharding", "partition", "consensus", "raft", "rate limit", "cache", "latency", "throughput"],
    "ai_engineering": ["llm", "rag", "agent", "prompt", "embedding", "vector", "retrieval", "vllm", "inference", "speculative", "mcp", "tool"],
}


def _detect_topic(text: str, hint: Optional[str] = None) -> str:
    if hint and hint != "auto" and hint in TOPIC_KEYWORDS:
        return hint
    lower = text.lower()
    best_topic = "ai_engineering"
    best_score = 0
    for topic, kws in TOPIC_KEYWORDS.items():
        score = sum(lower.count(kw) for kw in kws)
        if score > best_score:
            best_score = score
            best_topic = topic
    return best_topic


def _extract_article_from_url(url: str) -> tuple[str, str, list[str], str]:
    """Fetches a URL and extracts (title, host_label, key_sentences, full_text)."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Please provide a valid http:// or https:// URL.")

    host = parsed.netloc.replace("www.", "")
    with httpx.Client(
        timeout=20.0,
        follow_redirects=True,
        headers={"User-Agent": "Mozilla/5.0 (compatible; QuarksPulseBot/1.0)"},
    ) as client:
        resp = client.get(url)
        resp.raise_for_status()
        html = resp.text

    soup = BeautifulSoup(html, "html.parser")
    raw_title = ""
    og_title = soup.find("meta", attrs={"property": "og:title"})
    if og_title and og_title.get("content"):
        raw_title = str(og_title["content"]).strip()
    elif soup.title and soup.title.string:
        raw_title = soup.title.string.strip()
    else:
        h1 = soup.find("h1")
        raw_title = h1.get_text(" ", strip=True) if h1 else host

    meta_desc = ""
    desc_tag = soup.find("meta", attrs={"name": "description"}) or soup.find(
        "meta", attrs={"property": "og:description"}
    )
    if desc_tag and desc_tag.get("content"):
        meta_desc = str(desc_tag["content"]).strip()

    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript", "svg"]):
        tag.decompose()

    # Extract meaningful paragraphs and headings
    blocks: list[str] = []
    if meta_desc:
        blocks.append(meta_desc)
    for elem in soup.find_all(["h2", "h3", "p", "li"]):
        txt = " ".join(elem.get_text(" ", strip=True).split())
        if 35 <= len(txt) <= 320 and not txt.lower().startswith(("cookie", "subscribe", "sign in", "log in")):
            if txt not in blocks:
                blocks.append(txt)
        if len(blocks) >= 25:
            break

    full_text = "\n".join(blocks)[:6000]
    if not full_text:
        full_text = " ".join(soup.get_text(" ").split())[:4000]

    # Split into concise slide-friendly sentences
    sentences: list[str] = []
    for block in blocks:
        for sent in re.split(r"(?<=[.!?])\s+", block):
            s = sent.strip()
            if 35 <= len(s) <= 135 and s not in sentences:
                sentences.append(s)
            if len(sentences) >= 12:
                break
        if len(sentences) >= 12:
            break

    clean_title = re.sub(r"\s+", " ", raw_title).strip()[:175]
    return clean_title, host, sentences, full_text


def _extract_tags(text: str, topic: str) -> list[str]:
    lower = text.lower()
    found: list[str] = []
    for kws in TOPIC_KEYWORDS.values():
        for kw in kws:
            slug = kw.replace(" ", "-")
            if kw in lower and slug not in found:
                found.append(slug)
            if len(found) >= 4:
                return found
    if not found:
        found = [topic.replace("_", "-"), "architecture", "engineering"]
    return found[:4]


def _synthesize_extractive_dual_track(
    url: str,
    url_hash: str,
    title: str,
    host: str,
    sentences: list[str],
    full_text: str,
    topic: str,
) -> list[dict[str, Any]]:
    """
    Deterministic extractive synthesizer used when GEMINI_API_KEY is not configured,
    producing crisp dual-track IC + Leader 4-slide decks directly from the real page content.
    """
    tags = _extract_tags(f"{title} {full_text}", topic)
    short_headline = title[:62].rstrip(" -|:")
    sub = (
        sentences[0][:112]
        if sentences
        else f"Key engineering mechanics and strategic takeaways distilled from {host}."
    )

    s_mech = sentences[1:4] if len(sentences) >= 4 else [
        f"Core technical breakdown extracted from {host}.",
        "Focuses on production architecture trade-offs, latency, and operational reliability.",
        "Evaluate against your existing baseline metrics before rolling out broadly.",
    ]
    s_impl = sentences[4:7] if len(sentences) >= 7 else [
        "Start with a bounded pilot and capture reproducible telemetry traces.",
        "Automate validation and rollback gates in CI/CD before scaling traffic.",
        "Monitor throughput, p95 latency, and unit infrastructure cost continuously.",
    ]
    s_take = sentences[7:10] if len(sentences) >= 10 else [
        "Benchmark this approach against your current stack using realistic production workloads.",
        "Codify configs and guardrails in Git so every team member can reproduce results.",
        "Share the paired Leader brief to align stakeholders on ROI and rollout timeline.",
    ]

    caption_ic = (
        f"Technical deep dive distilled from {host}: {sentences[0]}"
        if sentences
        else f"Technical deep dive distilled from {host} covering architecture mechanics and production trade-offs."
    )
    caption_leader = (
        f"Executive summary of '{title}' ({host}): strategic implications, adoption readiness, and cost/risk lens for engineering leaders."
    )

    ic_post: dict[str, Any] = {
        "source_url": url,
        "source_url_hash": url_hash,
        "source_title": f"{host} — {title}"[:220],
        "track": "ic",
        "topic": topic,
        "depth_level": 2,
        "title": f"{title}"[:180],
        "caption": caption_ic[:500],
        "tags": tags,
        "slides": [
            {
                "slide_number": 1,
                "type": "cover",
                "headline": short_headline,
                "subheadline": sub,
            },
            {
                "slide_number": 2,
                "type": "content",
                "heading": "Core Technical Mechanics",
                "bullets": [b[:125] for b in s_mech[:3]],
            },
            {
                "slide_number": 3,
                "type": "content",
                "heading": "Implementation & Trade-Offs",
                "bullets": [b[:125] for b in s_impl[:3]],
                "callout": f"Distilled live from {host} — inspect the Work Toolkit tab for checklist & cloud equivalents.",
            },
            {
                "slide_number": 4,
                "type": "takeaway",
                "heading": "Engineering Takeaways",
                "bullets": [b[:125] for b in s_take[:3]],
            },
        ],
    }

    leader_post: dict[str, Any] = {
        "source_url": url,
        "source_url_hash": url_hash,
        "source_title": f"{host} — {title}"[:220],
        "track": "leader",
        "topic": topic,
        "depth_level": 2,
        "title": f"Executive Brief: {title}"[:180],
        "caption": caption_leader[:500],
        "tags": tags,
        "slides": [
            {
                "slide_number": 1,
                "type": "cover",
                "headline": short_headline,
                "subheadline": f"Executive Brief · Strategic ROI, Adoption Risk & Team Readiness ({host})",
            },
            {
                "slide_number": 2,
                "type": "content",
                "heading": "Why This Matters Now",
                "bullets": [b[:125] for b in s_mech[:3]],
                "callout": "Leadership lens: Align engineering effort with measurable latency, quality, or unit-cost ROI.",
            },
            {
                "slide_number": 3,
                "type": "content",
                "heading": "Adoption & Risk Guardrails",
                "bullets": [
                    "Validate value with a 2-week bounded pilot before committing platform-wide rewrites.",
                    "Require clear observability, cost attribution, and rollback gates prior to GA.",
                    "Check build-vs-buy trade-offs against existing AWS, Azure, or GCP commitments.",
                ],
            },
            {
                "slide_number": 4,
                "type": "takeaway",
                "heading": "Questions for Your Team",
                "bullets": [
                    "Where in our roadmap does this pattern remove our biggest bottleneck?",
                    "What is the baseline metric we want to improve within 30 days?",
                    "What operational overhead or vendor lock-in does adoption introduce?",
                ],
            },
        ],
    }

    ic_post["metadata"] = build_post_metadata(ic_post)
    leader_post["metadata"] = build_post_metadata(leader_post)
    return [ic_post, leader_post]


def build_dual_track_from_url(
    url: str,
    topic_hint: Optional[str] = "auto",
    provider: Optional[str] = None,
    model: Optional[str] = None,
) -> tuple[list[dict[str, Any]], str]:
    """
    Fetches any article/paper URL and builds a dual-track (IC + Leader) pair.
    Uses the configured LLM provider (Claude, OpenAI, or Gemini) if its API key is set,
    else deterministic extractive synthesis.
    Returns (posts_list, generation_engine).
    """
    title, host, sentences, full_text = _extract_article_from_url(url)
    url_hash = hash_source_url(url)
    detected_topic = _detect_topic(f"{title}\n{full_text}", topic_hint)

    if is_provider_configured(provider):
        try:
            src = RawSourceItem(
                source_url=url,
                source_url_hash=url_hash,
                source_title=f"{host} — {title}"[:220],
                source_name=host,
                default_topic=detected_topic,
                content=full_text,
            )
            posts, engine = structure_dual_track_posts(src, provider=provider, model=model)
            for p in posts:
                p["metadata"] = build_post_metadata(p)
            return posts, engine
        except Exception as exc:
            logger.warning("LLM URL structuring failed (%s); falling back to extractive studio.", exc)

    posts = _synthesize_extractive_dual_track(
        url=url,
        url_hash=url_hash,
        title=title,
        host=host,
        sentences=sentences,
        full_text=full_text,
        topic=detected_topic,
    )
    return posts, "extractive-studio"
