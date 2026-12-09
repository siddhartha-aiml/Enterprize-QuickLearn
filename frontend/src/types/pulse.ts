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
  | "depth_too_deep";

export type FeedBucket = "core" | "cross_skill" | "trending";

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

export const TOPICS: { id: TopicId; label: string; shortLabel: string; description: string }[] = [
  {
    id: "ai_engineering",
    label: "AI Engineering",
    shortLabel: "AI Eng",
    description: "LLM serving, RAG, agents, evals & inference",
  },
  {
    id: "data_engineering",
    label: "Data Engineering",
    shortLabel: "Data Eng",
    description: "Iceberg, Lakehouses, Kafka, dbt & contracts",
  },
  {
    id: "system_design",
    label: "System Design",
    shortLabel: "System Design",
    description: "Distributed systems, Postgres, caching & scale",
  },
  {
    id: "ml_ds",
    label: "ML & Data Science",
    shortLabel: "ML & DS",
    description: "Feature stores, fine-tuning, distillation & MLOps",
  },
  {
    id: "applied_ai_research",
    label: "Applied AI Research",
    shortLabel: "AI Research",
    description: "FlashAttention, architectures & frontier papers",
  },
  {
    id: "devops_mlops",
    label: "DevOps / MLOps / AIOps",
    shortLabel: "MLOps & AIOps",
    description: "GitOps, K8s GPU scaling, OTel tracing & AIOps",
  },
  {
    id: "cloud_platforms",
    label: "Cloud (AWS / Azure / GCP)",
    shortLabel: "AWS·Azure·GCP",
    description: "Bedrock, Azure Foundry, Vertex AI, IAM & FinOps",
  },
];

export const TOPIC_MAP: Record<string, { label: string; shortLabel: string }> = Object.fromEntries(
  TOPICS.map((t) => [t.id, { label: t.label, shortLabel: t.shortLabel }])
);

export const DEPTH_LEVELS: { value: 1 | 2 | 3; label: string; description: string }[] = [
  {
    value: 1,
    label: "Foundational",
    description: "Clear mental models, decision frameworks & core concepts",
  },
  {
    value: 2,
    label: "Practitioner",
    description: "Production patterns, architecture trade-offs & real benchmarks",
  },
  {
    value: 3,
    label: "Advanced",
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
