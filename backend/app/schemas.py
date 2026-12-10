from datetime import datetime
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

VALID_TOPICS = {
    "data_engineering",
    "ml_ds",
    "ai_engineering",
    "applied_ai_research",
    "system_design",
    "devops_mlops",
    "cloud_platforms",
}

TrackType = Literal["ic", "leader"]
EventType = Literal[
    "impression",
    "dwell",
    "swipe_complete",
    "save",
    "unsave",
    "click_source",
    "depth_too_basic",
    "depth_just_right",
    "depth_too_deep",
    "pulse_check_correct",
    "pulse_check_wrong",
]
FeedBucketType = Literal["core", "cross_skill", "trending"]
LLMProviderType = Literal["claude", "openai", "gemini"]
EmbeddingProviderType = Literal["auto", "local", "openai", "gemini"]


class ProfileUpsertRequest(BaseModel):
    track: TrackType
    focus_topics: list[str] = Field(..., min_length=1, max_length=10)
    depth_level: int = Field(default=2, ge=1, le=3)

    @field_validator("focus_topics")
    @classmethod
    def validate_topics(cls, value: list[str]) -> list[str]:
        cleaned = []
        for topic in value:
            t = topic.strip().lower()
            if t not in VALID_TOPICS:
                raise ValueError(f"Unsupported topic: {topic}. Allowed: {sorted(VALID_TOPICS)}")
            if t not in cleaned:
                cleaned.append(t)
        if not cleaned:
            raise ValueError("At least one focus topic is required.")
        return cleaned


class ProfileResponse(BaseModel):
    profile_id: UUID
    track: TrackType
    focus_topics: list[str]
    depth_level: int
    topic_depths: dict[str, int] = Field(default_factory=dict)
    has_preference_embedding: bool
    created_at: datetime
    updated_at: datetime


class SlideResponse(BaseModel):
    id: UUID
    slide_number: int
    image_url: str
    alt_text: str


class PostResponse(BaseModel):
    id: UUID
    source_url: str
    source_title: str
    track: TrackType
    topic: str
    depth_level: int
    title: str
    caption: str
    tags: list[str]
    slide_count: int
    published_at: datetime
    slides: list[SlideResponse]
    is_saved: bool = False
    user_depth_feedback: Optional[str] = None
    feed_bucket: FeedBucketType = "core"
    score: Optional[float] = None
    twin_post_id: Optional[UUID] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class FeedResponse(BaseModel):
    items: list[PostResponse]
    next_cursor: Optional[str] = None
    has_more: bool = False
    track: TrackType
    total_returned: int


class InteractionEventIn(BaseModel):
    post_id: UUID
    event_type: EventType
    value_numeric: Optional[float] = None


class EventBatchRequest(BaseModel):
    events: list[InteractionEventIn] = Field(..., min_length=1, max_length=200)


class EventBatchResponse(BaseModel):
    accepted: int
    embedding_updated: bool
    depth_adjustments: dict[str, int] = Field(default_factory=dict)


class BookmarksResponse(BaseModel):
    items: list[PostResponse]
    total: int


class DailyPulseResponse(BaseModel):
    date: str
    track: TrackType
    items: list[PostResponse]
    completed_ids: list[UUID] = Field(default_factory=list)
    completed_count: int
    total_count: int
    streak_days: int
    estimated_minutes: int


class TopicRadarStat(BaseModel):
    topic: str
    label: str
    depth_level: int
    score: int
    decks_completed: int
    saves: int
    quiz_correct: int
    quiz_total: int
    is_focus: bool


class SkillRadarResponse(BaseModel):
    profile_id: Optional[UUID] = None
    track: TrackType
    streak_days: int
    total_decks_completed: int
    total_saved: int
    quiz_accuracy: Optional[int] = None
    topics: list[TopicRadarStat]


class PlaybookItem(BaseModel):
    id: str
    title: str
    subtitle: str
    estimated_minutes: int
    accent_color: str
    items: list[PostResponse]


class PlaybooksListResponse(BaseModel):
    track: TrackType
    playbooks: list[PlaybookItem]


class StudioGenerateRequest(BaseModel):
    url: str = Field(..., min_length=8, max_length=2000)
    topic: Optional[str] = "auto"
    provider: Optional[LLMProviderType] = None
    model: Optional[str] = None


class StudioGenerateResponse(BaseModel):
    already_exists: bool
    engine: Optional[str] = None
    ic_post: Optional[PostResponse] = None
    leader_post: Optional[PostResponse] = None


class LLMModelOption(BaseModel):
    id: str
    label: str
    note: str


class LLMProviderInfo(BaseModel):
    id: LLMProviderType
    label: str
    short_label: str
    description: str
    env_var: str
    default_model: str
    selected_model: str
    models: list[LLMModelOption]
    configured: bool
    key_hint: Optional[str] = None
    key_source: Literal["ui", "env", "none"]


class LLMConfigResponse(BaseModel):
    active_provider: LLMProviderType
    active_model: str
    active_configured: bool
    embedding_provider: EmbeddingProviderType
    effective_embedding_backend: Literal["openai", "gemini", "local"]
    providers: dict[str, LLMProviderInfo]


class LLMConfigUpdateRequest(BaseModel):
    active_provider: Optional[LLMProviderType] = None
    models: Optional[dict[str, str]] = None
    api_keys: Optional[dict[str, str]] = None
    clear_api_keys: Optional[list[str]] = None
    embedding_provider: Optional[EmbeddingProviderType] = None


class LLMTestRequest(BaseModel):
    provider: Optional[LLMProviderType] = None
    model: Optional[str] = None
    api_key: Optional[str] = None


class LLMTestResponse(BaseModel):
    ok: bool
    provider: LLMProviderType
    model: str
    latency_ms: int
    message: str


class AdminIngestRequest(BaseModel):
    mode: Literal["ingest", "seed"] = "ingest"
    max_sources: Optional[int] = Field(default=None, ge=1, le=25)
    force_seed: bool = False
    provider: Optional[LLMProviderType] = None
    model: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    database: str
    published_posts: int
