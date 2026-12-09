import type {
  BookmarksResponse,
  EventBatchResponse,
  FeedResponse,
  InteractionEvent,
  Profile,
  TopicId,
  TrackType,
} from "@/types/pulse";

const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "/api/v1").replace(/\/$/, "");
const PROFILE_ID_KEY = "quarks_pulse_profile_id";
const ONBOARDED_KEY = "quarks_pulse_onboarded";

export function getStoredProfileId(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(PROFILE_ID_KEY);
}

export function setStoredProfileId(id: string): void {
  if (typeof window === "undefined") return;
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
  if (typeof window === "undefined") return false;
  return window.localStorage.getItem(ONBOARDED_KEY) === "true";
}

export function markOnboardedLocally(): void {
  if (typeof window === "undefined") return;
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

export async function upsertProfile(
  profileId: string,
  payload: { track: TrackType; focus_topics: TopicId[]; depth_level: 1 | 2 | 3 }
): Promise<Profile> {
  const res = await fetch(`${API_BASE}/profiles`, {
    method: "POST",
    headers: buildHeaders(profileId),
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error(`Failed to save profile (${res.status})`);
  }
  return res.json();
}

export async function fetchMyProfile(profileId: string): Promise<Profile | null> {
  const res = await fetch(`${API_BASE}/profiles/me`, {
    method: "GET",
    headers: buildHeaders(profileId),
    cache: "no-store",
  });
  if (res.status === 404) return null;
  if (!res.ok) {
    throw new Error(`Failed to fetch profile (${res.status})`);
  }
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
  query.set("limit", String(params.limit ?? 10));
  if (params.cursor) {
    query.set("cursor", params.cursor);
  }
  const res = await fetch(`${API_BASE}/feed?${query.toString()}`, {
    method: "GET",
    headers: buildHeaders(params.profileId),
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(`Failed to load feed (${res.status})`);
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
  if (!res.ok) {
    throw new Error(`Failed to load bookmarks (${res.status})`);
  }
  return res.json();
}
