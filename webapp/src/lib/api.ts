import type {
  BookmarksResponse,
  DailyPulseResponse,
  EventBatchResponse,
  FeedResponse,
  InteractionEvent,
  LLMConfigResponse,
  LLMConfigUpdatePayload,
  LLMProviderId,
  LLMTestResponse,
  PlaybooksResponse,
  Post,
  Profile,
  SkillRadarResponse,
  StudioGenerateResponse,
  TopicId,
  TrackType,
} from "@/types/pulse";

const API_BASE = (import.meta.env.VITE_API_URL || "/api/v1").replace(/\/$/, "");
const PROFILE_ID_KEY = "quarks_pulse_profile_id";
const ONBOARDED_KEY = "quarks_pulse_onboarded";

export function getStoredProfileId(): string | null {
  return window.localStorage.getItem(PROFILE_ID_KEY);
}

export function setStoredProfileId(id: string): void {
  window.localStorage.setItem(PROFILE_ID_KEY, id);
}

export function getOrCreateProfileId(): string {
  const existing = getStoredProfileId();
  if (existing) return existing;
  const generated =
    typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
      ? crypto.randomUUID()
      : "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
          const r = (Math.random() * 16) | 0;
          const v = c === "x" ? r : (r & 0x3) | 0x8;
          return v.toString(16);
        });
  setStoredProfileId(generated);
  return generated;
}

export function isOnboardedLocally(): boolean {
  return window.localStorage.getItem(ONBOARDED_KEY) === "true";
}

export function markOnboardedLocally(): void {
  window.localStorage.setItem(ONBOARDED_KEY, "true");
}

function buildHeaders(profileId?: string | null): HeadersInit {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (profileId) {
    headers["X-Profile-Id"] = profileId;
  }
  return headers;
}

export function getPostPdfExportUrl(postId: string): string {
  return `${API_BASE}/posts/${postId}/export.pdf`;
}

export async function upsertProfile(
  profileId: string,
  payload: { track: TrackType; focus_topics: TopicId[]; depth_level: 1 | 2 | 3 }
): Promise<Profile> {
  const res = await fetch(`${API_BASE}/profiles`, {
    method: "POST",
    headers: buildHeaders(profileId),
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`Failed to save profile (${res.status})`);
  return res.json();
}

export async function fetchMyProfile(profileId: string): Promise<Profile | null> {
  const res = await fetch(`${API_BASE}/profiles/me`, {
    method: "GET",
    headers: buildHeaders(profileId),
    cache: "no-store",
  });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`Failed to fetch profile (${res.status})`);
  return res.json();
}

export async function fetchFeed(params: {
  profileId: string | null;
  track: TrackType;
  cursor?: string | null;
  limit?: number;
}): Promise<FeedResponse> {
  const query = new URLSearchParams();
  query.set("track", params.track);
  query.set("limit", String(params.limit ?? 20));
  if (params.cursor) query.set("cursor", params.cursor);
  const res = await fetch(`${API_BASE}/feed?${query.toString()}`, {
    method: "GET",
    headers: buildHeaders(params.profileId),
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Failed to load feed (${res.status})`);
  return res.json();
}

export async function fetchPostById(postId: string, profileId: string | null): Promise<Post> {
  const res = await fetch(`${API_BASE}/posts/${postId}`, {
    method: "GET",
    headers: buildHeaders(profileId),
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Failed to load deck (${res.status})`);
  return res.json();
}

export async function fetchDailyPulse(
  profileId: string | null,
  track: TrackType
): Promise<DailyPulseResponse> {
  const res = await fetch(`${API_BASE}/pulse/daily?track=${track}`, {
    method: "GET",
    headers: buildHeaders(profileId),
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Failed to load Daily 5 (${res.status})`);
  return res.json();
}

export async function fetchSkillRadar(profileId: string | null): Promise<SkillRadarResponse> {
  const res = await fetch(`${API_BASE}/profiles/skill-radar`, {
    method: "GET",
    headers: buildHeaders(profileId),
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Failed to load skill radar (${res.status})`);
  return res.json();
}

export async function fetchPlaybooks(
  profileId: string | null,
  track: TrackType
): Promise<PlaybooksResponse> {
  const res = await fetch(`${API_BASE}/playbooks?track=${track}`, {
    method: "GET",
    headers: buildHeaders(profileId),
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Failed to load playbooks (${res.status})`);
  return res.json();
}

export async function fetchLLMConfig(): Promise<LLMConfigResponse> {
  const res = await fetch(`${API_BASE}/llm/config`, {
    method: "GET",
    headers: buildHeaders(null),
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Failed to load AI model settings (${res.status})`);
  return res.json();
}

export async function updateLLMConfig(
  payload: LLMConfigUpdatePayload
): Promise<LLMConfigResponse> {
  const res = await fetch(`${API_BASE}/llm/config`, {
    method: "PUT",
    headers: buildHeaders(null),
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    let msg = `Failed to save AI model settings (${res.status})`;
    try {
      const errData = await res.json();
      if (errData?.detail) msg = String(errData.detail);
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json();
}

export async function testLLMConnection(payload: {
  provider?: LLMProviderId;
  model?: string;
  api_key?: string;
}): Promise<LLMTestResponse> {
  const res = await fetch(`${API_BASE}/llm/test`, {
    method: "POST",
    headers: buildHeaders(null),
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    let msg = `Connection test failed (${res.status})`;
    try {
      const errData = await res.json();
      if (errData?.detail) msg = String(errData.detail);
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json();
}

export async function generateDeckFromUrl(
  profileId: string | null,
  payload: { url: string; topic?: string; provider?: LLMProviderId; model?: string }
): Promise<StudioGenerateResponse> {
  const res = await fetch(`${API_BASE}/studio/generate`, {
    method: "POST",
    headers: buildHeaders(profileId),
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    let msg = `Generation failed (${res.status})`;
    try {
      const errData = await res.json();
      if (errData?.detail) msg = String(errData.detail);
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json();
}

export async function sendEventsBatch(
  profileId: string,
  events: InteractionEvent[],
  keepalive = false
): Promise<EventBatchResponse | null> {
  if (!events.length) return null;
  const res = await fetch(`${API_BASE}/events/batch`, {
    method: "POST",
    headers: buildHeaders(profileId),
    body: JSON.stringify({ events }),
    keepalive,
  });
  if (!res.ok) return null;
  return res.json();
}

export async function fetchBookmarks(profileId: string): Promise<BookmarksResponse> {
  const res = await fetch(`${API_BASE}/bookmarks`, {
    method: "GET",
    headers: buildHeaders(profileId),
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Failed to load bookmarks (${res.status})`);
  return res.json();
}
