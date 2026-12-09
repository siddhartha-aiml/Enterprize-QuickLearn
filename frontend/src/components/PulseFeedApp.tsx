"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowLeft, Bookmark, Loader2, RefreshCw } from "lucide-react";
import { CarouselPostCard } from "@/components/CarouselPostCard";
import { OnboardingModal } from "@/components/OnboardingModal";
import { TopBar } from "@/components/TopBar";
import { useTelemetry } from "@/hooks/useTelemetry";
import {
  fetchBookmarks,
  fetchFeed,
  fetchMyProfile,
  getOrCreateProfileId,
  isOnboardedLocally,
  markOnboardedLocally,
  setStoredProfileId,
  upsertProfile,
} from "@/lib/api";
import {
  DEPTH_LABELS,
  TOPIC_MAP,
  type EventType,
  type Post,
  type Profile,
  type TopicId,
  type TrackType,
} from "@/types/pulse";

export function PulseFeedApp() {
  const [profileId, setProfileId] = useState<string | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [activeTrack, setActiveTrack] = useState<TrackType>("ic");
  const [showOnboarding, setShowOnboarding] = useState(false);
  const [booting, setBooting] = useState(true);

  const [posts, setPosts] = useState<Post[]>([]);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [hasMore, setHasMore] = useState(false);
  const [loadingFeed, setLoadingFeed] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [feedError, setFeedError] = useState<string | null>(null);

  const [showBookmarks, setShowBookmarks] = useState(false);
  const [bookmarks, setBookmarks] = useState<Post[]>([]);
  const [loadingBookmarks, setLoadingBookmarks] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const loadMoreRef = useRef<HTMLDivElement | null>(null);
  const toastTimerRef = useRef<number | null>(null);

  const showToast = useCallback((msg: string) => {
    setToast(msg);
    if (toastTimerRef.current) window.clearTimeout(toastTimerRef.current);
    toastTimerRef.current = window.setTimeout(() => setToast(null), 2600);
  }, []);

  const { trackImmediate, registerPostElement } = useTelemetry({
    profileId,
    enabled: !showOnboarding && !showBookmarks && Boolean(profileId),
    onBatchResponse: (resp) => {
      const adjustedTopics = Object.entries(resp.depth_adjustments || {});
      if (adjustedTopics.length > 0) {
        const [topic, newDepth] = adjustedTopics[0];
        const label = TOPIC_MAP[topic]?.shortLabel ?? topic;
        showToast(`${label} calibrated → ${DEPTH_LABELS[newDepth] ?? `L${newDepth}`}`);
      }
    },
  });

  const loadFeedPage = useCallback(
    async (pid: string | null, track: TrackType, cursor: string | null = null, append = false) => {
      if (append) setLoadingMore(true);
      else setLoadingFeed(true);
      setFeedError(null);

      try {
        const data = await fetchFeed({ profileId: pid, track, cursor, limit: 10 });
        setPosts((prev) => {
          if (!append) return data.items;
          const seen = new Set(prev.map((p) => p.id));
          return [...prev, ...data.items.filter((p) => !seen.has(p.id))];
        });
        setNextCursor(data.next_cursor);
        setHasMore(data.has_more);
      } catch (err) {
        setFeedError(err instanceof Error ? err.message : "Could not load feed.");
      } finally {
        setLoadingFeed(false);
        setLoadingMore(false);
      }
    },
    []
  );

  const loadBookmarksList = useCallback(async (pid: string) => {
    setLoadingBookmarks(true);
    try {
      const resp = await fetchBookmarks(pid);
      setBookmarks(resp.items);
    } catch {
      // ignore transient errors
    } finally {
      setLoadingBookmarks(false);
    }
  }, []);

  // Bootstrap anonymous profile from localStorage
  useEffect(() => {
    let active = true;
    async function bootstrap() {
      const existingStoredId = isOnboardedLocally() ? getOrCreateProfileId() : null;
      const pid = existingStoredId ?? getOrCreateProfileId();
      if (!active) return;
      setProfileId(pid);

      if (!existingStoredId) {
        setShowOnboarding(true);
        try {
          await loadFeedPage(null, "ic", null, false);
        } finally {
          if (active) setBooting(false);
        }
        return;
      }

      try {
        const existing = await fetchMyProfile(pid);
        if (!active) return;
        if (existing) {
          setProfile(existing);
          setActiveTrack(existing.track);
          markOnboardedLocally();
          await Promise.all([
            loadFeedPage(pid, existing.track, null, false),
            loadBookmarksList(pid),
          ]);
        } else {
          setShowOnboarding(true);
          await loadFeedPage(null, "ic", null, false);
        }
      } catch {
        if (!active) return;
        setShowOnboarding(true);
      } finally {
        if (active) setBooting(false);
      }
    }
    void bootstrap();
    return () => {
      active = false;
    };
  }, [loadFeedPage, loadBookmarksList]);

  // Infinite scroll sentinel
  useEffect(() => {
    if (showBookmarks || !hasMore || !nextCursor || loadingMore || loadingFeed) return;
    const node = loadMoreRef.current;
    if (!node) return;

    const io = new IntersectionObserver(
      (entries) => {
        if (entries[0]?.isIntersecting) {
          void loadFeedPage(profileId, activeTrack, nextCursor, true);
        }
      },
      { rootMargin: "250px" }
    );
    io.observe(node);
    return () => io.disconnect();
  }, [showBookmarks, hasMore, nextCursor, loadingMore, loadingFeed, profileId, activeTrack, loadFeedPage]);

  const handleCompleteOnboarding = async (selection: {
    track: TrackType;
    focus_topics: TopicId[];
    depth_level: 1 | 2 | 3;
  }) => {
    const pid = profileId || getOrCreateProfileId();
    const saved = await upsertProfile(pid, selection);
    setStoredProfileId(saved.profile_id);
    setProfileId(saved.profile_id);
    setProfile(saved);
    setActiveTrack(saved.track);
    markOnboardedLocally();
    setShowOnboarding(false);
    setShowBookmarks(false);
    showToast(`Feed personalized for ${saved.track === "ic" ? "IC" : "Leader"} track`);
    await Promise.all([
      loadFeedPage(saved.profile_id, saved.track, null, false),
      loadBookmarksList(saved.profile_id),
    ]);
  };

  const handleTrackChange = (newTrack: TrackType) => {
    if (newTrack === activeTrack && !showBookmarks) return;
    setActiveTrack(newTrack);
    setShowBookmarks(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
    void loadFeedPage(profileId, newTrack, null, false);
  };

  const handleToggleBookmarks = () => {
    const next = !showBookmarks;
    setShowBookmarks(next);
    if (next && profileId) {
      void loadBookmarksList(profileId);
    }
  };

  const handleToggleSave = (post: Post) => {
    const nextSaved = !post.is_saved;
    // Optimistic update across both feed & bookmarks
    setPosts((prev) => prev.map((p) => (p.id === post.id ? { ...p, is_saved: nextSaved } : p)));
    setBookmarks((prev) => {
      if (nextSaved) {
        if (prev.some((b) => b.id === post.id)) return prev;
        return [{ ...post, is_saved: true }, ...prev];
      }
      return prev.filter((b) => b.id !== post.id);
    });
    trackImmediate(post.id, nextSaved ? "save" : "unsave");
    showToast(nextSaved ? "Saved to bookmarks" : "Removed from bookmarks");
  };

  const handleClickSource = (post: Post) => {
    trackImmediate(post.id, "click_source");
  };

  const handleSwipeComplete = (post: Post) => {
    trackImmediate(post.id, "swipe_complete", post.slide_count);
  };

  const handleDepthFeedback = (
    post: Post,
    feedback: Extract<EventType, "depth_too_basic" | "depth_just_right" | "depth_too_deep">
  ) => {
    setPosts((prev) =>
      prev.map((p) => (p.id === post.id ? { ...p, user_depth_feedback: feedback } : p))
    );
    setBookmarks((prev) =>
      prev.map((p) => (p.id === post.id ? { ...p, user_depth_feedback: feedback } : p))
    );
    trackImmediate(post.id, feedback);
    if (feedback === "depth_just_right") {
      showToast("Got it — keeping this depth level");
    }
  };

  return (
    <div className="min-h-screen bg-[#070b13]">
      <TopBar
        activeTrack={activeTrack}
        onTrackChange={handleTrackChange}
        showBookmarks={showBookmarks}
        onToggleBookmarks={handleToggleBookmarks}
        bookmarkCount={bookmarks.length}
        onOpenPreferences={() => setShowOnboarding(true)}
      />

      {/* Centered 480px mobile-style feed column on desktop, full-bleed on mobile */}
      <main className="mx-auto max-w-[480px] pb-16 sm:px-3 sm:pt-4">
        {showBookmarks ? (
          <div>
            <div className="mb-3 flex items-center justify-between px-3.5 pt-3 sm:px-1 sm:pt-0">
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setShowBookmarks(false)}
                  className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
                  aria-label="Back to feed"
                >
                  <ArrowLeft className="h-4 w-4" />
                </button>
                <h1 className="text-base font-bold text-slate-100">Saved Bookmarks</h1>
              </div>
              <span className="text-xs text-slate-400">{bookmarks.length} saved</span>
            </div>

            {loadingBookmarks ? (
              <div className="flex flex-col items-center justify-center py-20 text-slate-400">
                <Loader2 className="h-6 w-6 animate-spin text-sky-400" />
                <p className="mt-2 text-xs">Loading saved posts...</p>
              </div>
            ) : bookmarks.length === 0 ? (
              <div className="mx-4 mt-8 rounded-2xl border border-slate-800 bg-[#0b101d] p-8 text-center">
                <Bookmark className="mx-auto h-8 w-8 text-slate-600" />
                <h2 className="mt-3 text-sm font-semibold text-slate-200">No bookmarks yet</h2>
                <p className="mt-1 text-xs text-slate-400">
                  Tap Save on any carousel in your feed to build your quick-reference library.
                </p>
                <button
                  type="button"
                  onClick={() => setShowBookmarks(false)}
                  className="mt-4 rounded-lg bg-sky-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-sky-400"
                >
                  Explore Feed
                </button>
              </div>
            ) : (
              <div className="space-y-4">
                {bookmarks.map((post) => (
                  <CarouselPostCard
                    key={post.id}
                    post={post}
                    onToggleSave={handleToggleSave}
                    onClickSource={handleClickSource}
                    onSwipeComplete={handleSwipeComplete}
                    onDepthFeedback={handleDepthFeedback}
                  />
                ))}
              </div>
            )}
          </div>
        ) : (
          <div>
            {/* Subtle track context bar */}
            <div className="flex items-center justify-between px-3.5 pb-2.5 pt-2.5 text-[11px] text-slate-400 sm:px-1 sm:pt-0">
              <span>
                Showing{" "}
                <strong className={activeTrack === "ic" ? "text-sky-400" : "text-amber-400"}>
                  {activeTrack === "ic" ? "IC Technical" : "Executive Leader"}
                </strong>{" "}
                feed
              </span>
              <button
                type="button"
                onClick={() => void loadFeedPage(profileId, activeTrack, null, false)}
                className="inline-flex items-center gap-1 text-slate-400 hover:text-slate-200"
              >
                <RefreshCw className={`h-3 w-3 ${loadingFeed ? "animate-spin" : ""}`} />
                Refresh
              </button>
            </div>

            {booting || (loadingFeed && posts.length === 0) ? (
              <div className="space-y-4 px-3 sm:px-0">
                {[1, 2].map((i) => (
                  <div
                    key={i}
                    className="animate-pulse rounded-2xl border border-slate-800/80 bg-[#0b101d] p-4"
                  >
                    <div className="mb-3 flex justify-between">
                      <div className="h-4 w-32 rounded bg-slate-800" />
                      <div className="h-4 w-12 rounded bg-slate-800" />
                    </div>
                    <div className="aspect-[4/5] w-full rounded-xl bg-slate-900" />
                    <div className="mt-3 h-4 w-3/4 rounded bg-slate-800" />
                  </div>
                ))}
              </div>
            ) : feedError ? (
              <div className="mx-4 mt-8 rounded-2xl border border-rose-500/30 bg-rose-500/10 p-6 text-center">
                <p className="text-sm font-semibold text-rose-200">Unable to load feed</p>
                <p className="mt-1 text-xs text-rose-300/80">{feedError}</p>
                <button
                  type="button"
                  onClick={() => void loadFeedPage(profileId, activeTrack, null, false)}
                  className="mt-4 rounded-lg bg-slate-100 px-4 py-2 text-xs font-bold text-slate-950"
                >
                  Retry
                </button>
              </div>
            ) : posts.length === 0 ? (
              <div className="mx-4 mt-8 rounded-2xl border border-slate-800 bg-[#0b101d] p-8 text-center">
                <Loader2 className="mx-auto h-7 w-7 animate-spin text-sky-400" />
                <h2 className="mt-3 text-sm font-semibold text-slate-200">
                  Rendering initial carousels...
                </h2>
                <p className="mt-1 text-xs text-slate-400">
                  The content worker is generating 1080&times;1350 visual slides via Playwright. Refresh in a few seconds.
                </p>
                <button
                  type="button"
                  onClick={() => void loadFeedPage(profileId, activeTrack, null, false)}
                  className="mt-4 rounded-lg bg-sky-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-sky-400"
                >
                  Check Again
                </button>
              </div>
            ) : (
              <div className="space-y-4">
                {posts.map((post) => (
                  <CarouselPostCard
                    key={post.id}
                    post={post}
                    registerElement={registerPostElement}
                    onToggleSave={handleToggleSave}
                    onClickSource={handleClickSource}
                    onSwipeComplete={handleSwipeComplete}
                    onDepthFeedback={handleDepthFeedback}
                  />
                ))}

                {/* Pagination sentinel */}
                <div ref={loadMoreRef} className="py-6 text-center">
                  {loadingMore ? (
                    <div className="inline-flex items-center gap-2 text-xs text-slate-400">
                      <Loader2 className="h-4 w-4 animate-spin text-sky-400" />
                      Loading more briefs...
                    </div>
                  ) : hasMore ? (
                    <button
                      type="button"
                      onClick={() => void loadFeedPage(profileId, activeTrack, nextCursor, true)}
                      className="rounded-lg border border-slate-800 bg-slate-900 px-4 py-2 text-xs font-semibold text-slate-300 hover:border-slate-700 hover:text-white"
                    >
                      Load more
                    </button>
                  ) : (
                    <p className="text-xs text-slate-500">
                      You&apos;re all caught up on the{" "}
                      {activeTrack === "ic" ? "IC" : "Leader"} track.
                    </p>
                  )}
                </div>
              </div>
            )}
          </div>
        )}
      </main>

      {/* Onboarding / Preferences Modal */}
      {showOnboarding && (
        <OnboardingModal
          initialTrack={profile?.track ?? activeTrack}
          initialTopics={profile?.focus_topics ?? ["ai_engineering", "data_engineering", "system_design"]}
          initialDepth={profile?.depth_level ?? 2}
          dismissible={Boolean(profile)}
          onClose={() => setShowOnboarding(false)}
          onComplete={handleCompleteOnboarding}
        />
      )}

      {/* Subtle Toast Notification */}
      {toast && (
        <div className="pointer-events-none fixed bottom-5 left-1/2 z-50 -translate-x-1/2">
          <div className="rounded-full border border-slate-700 bg-slate-900/95 px-4 py-2 text-xs font-semibold text-slate-100 shadow-lg shadow-black/50 backdrop-blur-md">
            {toast}
          </div>
        </div>
      )}
    </div>
  );
}
