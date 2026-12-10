export type TrackType = "ic" | "leader";

export type TopicId =
  | "data_engineering"
  | "ml_ds"
  | "ai_engineering"
  | "applied_ai_research"
  | "system_design"
  | "devops_mlops"
  | "cloud_platforms";

export type EventType =
  | "impression"
  | "dwell"
  | "swipe_complete"
  | "save"
  | "unsave"
  | "click_source"
  | "depth_too_basic"
  | "depth_just_right"
  | "depth_too_deep"
  | "pulse_check_correct"
  | "pulse_check_wrong";

export type FeedBucket = "core" | "cross_skill" | "trending";

export type ViewMode = "grid" | "stream";

export type SectionMode =
  | "feed"
  | "daily"
  | "trending"
  | "recent"
  | "bookmarks"
  | "radar"
  | "playbook";

export interface Profile {
  profile_id: string;
  track: TrackType;
  focus_topics: TopicId[];
  depth_level: 1 | 2 | 3;
  topic_depths: Record<string, number>;
  has_preference_embedding: boolean;
  created_at: string;
  updated_at: string;
}

export interface Slide {
  id: string;
  slide_number: number;
  image_url: string;
  alt_text: string;
}

export interface PostToolkit {
  starter_snippet?: {
    language: string;
    title: string;
    code: string;
  };
  checklist?: string[];
  review_questions?: string[];
  exec_brief?: string;
}

export interface CloudProviderMap {
  service: string;
  notes: string;
}

export interface PulseCheckQuiz {
  scenario: string;
  options: string[];
  correct_index: number;
  explanation: string;
}

export interface PostMetadata {
  toolkit?: PostToolkit;
  cloud_map?: {
    aws?: CloudProviderMap;
    azure?: CloudProviderMap;
    gcp?: CloudProviderMap;
  };
  pulse_check?: PulseCheckQuiz;
  playbooks?: string[];
}

export interface Post {
  id: string;
  source_url: string;
  source_title: string;
  track: TrackType;
  topic: TopicId;
  depth_level: 1 | 2 | 3;
  title: string;
  caption: string;
  tags: string[];
  slide_count: number;
  published_at: string;
  slides: Slide[];
  is_saved: boolean;
  user_depth_feedback: string | null;
  feed_bucket: FeedBucket;
  score: number | null;
  twin_post_id?: string | null;
  metadata?: PostMetadata;
}

export interface FeedResponse {
  items: Post[];
  next_cursor: string | null;
  has_more: boolean;
  track: TrackType;
  total_returned: number;
}

export interface InteractionEvent {
  post_id: string;
  event_type: EventType;
  value_numeric?: number;
}

export interface EventBatchResponse {
  accepted: number;
  embedding_updated: boolean;
  depth_adjustments: Record<string, number>;
}

export interface BookmarksResponse {
  items: Post[];
  total: number;
}

export interface DailyPulseResponse {
  date: string;
  track: TrackType;
  items: Post[];
  completed_ids: string[];
  completed_count: number;
  total_count: number;
  streak_days: number;
  estimated_minutes: number;
}

export interface TopicSkillMetric {
  topic: TopicId;
  label: string;
  depth_level: 1 | 2 | 3;
  score: number;
  decks_completed: number;
  saves: number;
  quiz_correct: number;
  quiz_total: number;
  is_focus: boolean;
}

export interface SkillRadarResponse {
  profile_id: string | null;
  track: TrackType;
  streak_days: number;
  total_decks_completed: number;
  total_saved: number;
  quiz_accuracy: number | null;
  topics: TopicSkillMetric[];
}

export interface PlaybookItem {
  id: string;
  title: string;
  subtitle: string;
  accent_color: string;
  estimated_minutes: number;
  items: Post[];
}

export interface PlaybooksResponse {
  track: TrackType;
  playbooks: PlaybookItem[];
}

export type LLMProviderId = "claude" | "openai" | "gemini";
export type EmbeddingProviderId = "auto" | "local" | "openai" | "gemini";

export interface LLMModelOption {
  id: string;
  label: string;
  note: string;
}

export interface LLMProviderInfo {
  id: LLMProviderId;
  label: string;
  short_label: string;
  description: string;
  env_var: string;
  default_model: string;
  selected_model: string;
  models: LLMModelOption[];
  configured: boolean;
  key_hint: string | null;
  key_source: "ui" | "env" | "none";
}

export interface LLMConfigResponse {
  active_provider: LLMProviderId;
  active_model: string;
  active_configured: boolean;
  embedding_provider: EmbeddingProviderId;
  effective_embedding_backend: "openai" | "gemini" | "local";
  providers: Record<LLMProviderId, LLMProviderInfo>;
}

export interface LLMConfigUpdatePayload {
  active_provider?: LLMProviderId;
  models?: Partial<Record<LLMProviderId, string>>;
  api_keys?: Partial<Record<LLMProviderId, string>>;
  clear_api_keys?: LLMProviderId[];
  embedding_provider?: EmbeddingProviderId;
}

export interface LLMTestResponse {
  ok: boolean;
  provider: LLMProviderId;
  model: string;
  latency_ms: number;
  message: string;
}

export interface StudioGenerateResponse {
  already_exists: boolean;
  engine?: string | null;
  ic_post: Post | null;
  leader_post: Post | null;
}

export const TOPICS: {
  id: TopicId;
  label: string;
  shortLabel: string;
  description: string;
  pastelBg: string;
}[] = [
  {
    id: "ai_engineering",
    label: "AI Engineering",
    shortLabel: "AI Eng",
    description: "LLM serving, RAG, agents, evals & inference",
    pastelBg: "#a9b5ef",
  },
  {
    id: "data_engineering",
    label: "Data Engineering",
    shortLabel: "Data Eng",
    description: "Iceberg, Lakehouses, Kafka, dbt & contracts",
    pastelBg: "#d6ecaa",
  },
  {
    id: "system_design",
    label: "System Design",
    shortLabel: "System Design",
    description: "Distributed systems, Postgres, caching & scale",
    pastelBg: "#d2c9f0",
  },
  {
    id: "ml_ds",
    label: "ML & Data Science",
    shortLabel: "ML & DS",
    description: "Feature stores, fine-tuning, distillation & MLOps",
    pastelBg: "#f3b1a8",
  },
  {
    id: "applied_ai_research",
    label: "Applied AI Research",
    shortLabel: "AI Research",
    description: "FlashAttention, architectures & frontier papers",
    pastelBg: "#f6dc84",
  },
  {
    id: "devops_mlops",
    label: "DevOps / MLOps / AIOps",
    shortLabel: "MLOps & AIOps",
    description: "GitOps, K8s GPU scaling, OTel tracing & AIOps",
    pastelBg: "#f2c0d6",
  },
  {
    id: "cloud_platforms",
    label: "Cloud (AWS / Azure / GCP)",
    shortLabel: "AWS·Azure·GCP",
    description: "Bedrock, Azure Foundry, Vertex AI, IAM & FinOps",
    pastelBg: "#a8dde3",
  },
];

export const TOPIC_MAP: Record<
  string,
  { label: string; shortLabel: string; pastelBg: string }
> = Object.fromEntries(
  TOPICS.map((t) => [t.id, { label: t.label, shortLabel: t.shortLabel, pastelBg: t.pastelBg }])
);

export const DEPTH_LEVELS: {
  value: 1 | 2 | 3;
  label: string;
  shortLabel: string;
  description: string;
}[] = [
  {
    value: 1,
    label: "Foundational",
    shortLabel: "L1 · Foundational",
    description: "Clear mental models, decision frameworks & core concepts",
  },
  {
    value: 2,
    label: "Practitioner",
    shortLabel: "L2 · Practitioner",
    description: "Production patterns, architecture trade-offs & real benchmarks",
  },
  {
    value: 3,
    label: "Advanced",
    shortLabel: "L3 · Advanced",
    description: "Deep internals, hardware kernels, edge cases & research papers",
  },
];

export const DEPTH_LABELS: Record<number, string> = {
  1: "Foundational",
  2: "Practitioner",
  3: "Advanced",
};

export function formatRelativeTime(isoDate: string): string {
  const diffMs = Date.now() - new Date(isoDate).getTime();
  const mins = Math.max(1, Math.floor(diffMs / 60000));
  if (mins < 60) return `${mins}m ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  if (days < 30) return `${days}d ago`;
  return new Date(isoDate).toLocaleDateString();
}
