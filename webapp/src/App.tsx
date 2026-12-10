import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowRight,
  BookMarked,
  Bookmark,
  Briefcase,
  CalendarCheck2,
  Clock,
  Code2,
  Flame,
  Loader2,
  Radar,
  SlidersHorizontal,
  Sparkles,
} from "lucide-react";
import { CommandPalette } from "@/components/CommandPalette";
import { DailyPulseView } from "@/components/DailyPulseView";
import { DeckReaderModal } from "@/components/DeckReaderModal";
import { FeedGridCard } from "@/components/FeedGridCard";
import { HeaderBar } from "@/components/HeaderBar";
import { LLMSettingsModal } from "@/components/LLMSettingsModal";
import { OnboardingModal } from "@/components/OnboardingModal";
import { Sidebar } from "@/components/Sidebar";
import { SkillRadarView } from "@/components/SkillRadarView";
import { StreamPostCard } from "@/components/StreamPostCard";
import { UrlToDeckBox } from "@/components/UrlToDeckBox";
import { useTelemetry } from "@/hooks/useTelemetry";
import {
  fetchBookmarks,
  fetchDailyPulse,
  fetchFeed,
  fetchLLMConfig,
  fetchMyProfile,
  fetchPlaybooks,
  fetchPostById,
  fetchSkillRadar,
  generateDeckFromUrl,
  getOrCreateProfileId,
  isOnboardedLocally,
  markOnboardedLocally,
  setStoredProfileId,
  upsertProfile,
} from "@/lib/api";
import {
  DEPTH_LABELS,
  TOPICS,
  TOPIC_MAP,
  type DailyPulseResponse,
  type EventType,
  type LLMConfigResponse,
  type LLMProviderId,
  type PlaybookItem,
  type Post,
  type Profile,
  type SectionMode,
  type SkillRadarResponse,
  type TopicId,
  type TrackType,
  type ViewMode,
} from "@/types/pulse";

export default function App() {
  const [theme, setTheme] = useState<"light" | "dark">(() => {
    try {
      return window.localStorage.getItem("quarks-pulse-theme") === "dark" ? "dark" : "light";
    } catch {
      return "light";
    }
  });

  const [profileId, setProfileId] = useState<string | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [activeTrack, setActiveTrack] = useState<TrackType>("ic");
  const [activeSection, setActiveSection] = useState<SectionMode>("feed");
  const [viewMode, setViewMode] = useState<ViewMode>("grid");
  const [selectedTopic, setSelectedTopic] = useState<TopicId | "all">("all");
  const [selectedPlaybookId, setSelectedPlaybookId] = useState<string | null>(null);
  const [depthFilter, setDepthFilter] = useState<0 | 1 | 2 | 3>(0);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);

  const [showOnboarding, setShowOnboarding] = useState(false);
  const [showLLMSettings, setShowLLMSettings] = useState(false);
  const [llmConfig, setLlmConfig] = useState<LLMConfigResponse | null>(null);
  const [booting, setBooting] = useState(true);

  const [posts, setPosts] = useState<Post[]>([]);
  const [extraPostsById, setExtraPostsById] = useState<Record<string, Post>>({});
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [hasMore, setHasMore] = useState(false);
  const [loadingFeed, setLoadingFeed] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [feedError, setFeedError] = useState<string | null>(null);

  const [bookmarks, setBookmarks] = useState<Post[]>([]);
  const [loadingBookmarks, setLoadingBookmarks] = useState(false);

  const [dailyPulse, setDailyPulse] = useState<DailyPulseResponse | null>(null);
  const [playbooks, setPlaybooks] = useState<PlaybookItem[]>([]);
  const [skillRadar, setSkillRadar] = useState<SkillRadarResponse | null>(null);

  const [readerState, setReaderState] = useState<{ postId: string; startSlide: number } | null>(
    null
  );
  const [flippingPerspective, setFlippingPerspective] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const loadMoreRef = useRef<HTMLDivElement | null>(null);
  const toastTimerRef = useRef<number | null>(null);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      window.localStorage.setItem("quarks-pulse-theme", theme);
    } catch {
      // ignore
    }
  }, [theme]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSearchOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const showToast = useCallback((msg: string) => {
    setToast(msg);
    if (toastTimerRef.current) window.clearTimeout(toastTimerRef.current);
    toastTimerRef.current = window.setTimeout(() => setToast(null), 3000);
  }, []);

  const refreshInsights = useCallback(async (pid: string | null, track: TrackType) => {
    try {
      const [daily, pbs, radar] = await Promise.all([
        fetchDailyPulse(pid, track),
        fetchPlaybooks(pid, track),
        fetchSkillRadar(pid),
      ]);
      setDailyPulse(daily);
      setPlaybooks(pbs.playbooks);
      setSkillRadar(radar);
    } catch {
      // keep existing UI state on transient errors
    }
  }, []);

  const { enqueueEvent, trackImmediate, registerPostElement } = useTelemetry({
    profileId,
    enabled:
      !showOnboarding &&
      activeSection !== "bookmarks" &&
      activeSection !== "radar" &&
      Boolean(profileId),
    onBatchResponse: (resp) => {
      const adjusted = Object.entries(resp.depth_adjustments || {});
      if (adjusted.length > 0) {
        setProfile((prev) =>
          prev
            ? {
                ...prev,
                topic_depths: {
                  ...(prev.topic_depths || {}),
                  ...resp.depth_adjustments,
                },
              }
            : prev
        );
        const [topic, newDepth] = adjusted[0];
        const label = TOPIC_MAP[topic]?.shortLabel ?? topic;
        showToast(`${label} depth calibrated → ${DEPTH_LABELS[newDepth] ?? `L${newDepth}`}`);
      }
      if (profileId) {
        void refreshInsights(profileId, activeTrack);
      }
    },
  });

  const loadFeedPage = useCallback(
    async (pid: string | null, track: TrackType, cursor: string | null = null, append = false) => {
      if (append) setLoadingMore(true);
      else setLoadingFeed(true);
      setFeedError(null);

      try {
        const data = await fetchFeed({ profileId: pid, track, cursor, limit: 20 });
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
      // ignore
    } finally {
      setLoadingBookmarks(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    void fetchLLMConfig()
      .then((cfg) => {
        if (active) setLlmConfig(cfg);
      })
      .catch(() => {
        // ignore if worker is still starting
      });
    return () => {
      active = false;
    };
  }, []);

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
          await Promise.all([loadFeedPage(null, "ic", null, false), refreshInsights(null, "ic")]);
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
            refreshInsights(pid, existing.track),
          ]);
        } else {
          setShowOnboarding(true);
          await Promise.all([loadFeedPage(null, "ic", null, false), refreshInsights(null, "ic")]);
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
  }, [loadFeedPage, loadBookmarksList, refreshInsights]);

  useEffect(() => {
    if (activeSection !== "feed" || !hasMore || !nextCursor || loadingMore || loadingFeed) return;
    const node = loadMoreRef.current;
    if (!node) return;
    const io = new IntersectionObserver(
      (entries) => {
        if (entries[0]?.isIntersecting) {
          void loadFeedPage(profileId, activeTrack, nextCursor, true);
        }
      },
      { rootMargin: "320px" }
    );
    io.observe(node);
    return () => io.disconnect();
  }, [
    activeSection,
    hasMore,
    nextCursor,
    loadingMore,
    loadingFeed,
    profileId,
    activeTrack,
    loadFeedPage,
  ]);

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
    setActiveSection("feed");
    showToast(`Feed ready for ${saved.track === "ic" ? "IC Technical" : "Leader Brief"}`);
    await Promise.all([
      loadFeedPage(saved.profile_id, saved.track, null, false),
      loadBookmarksList(saved.profile_id),
      refreshInsights(saved.profile_id, saved.track),
    ]);
  };

  const handleTrackChange = (newTrack: TrackType) => {
    if (newTrack === activeTrack && activeSection === "feed") return;
    setActiveTrack(newTrack);
    if (activeSection === "bookmarks") setActiveSection("feed");
    setSelectedTopic("all");
    window.scrollTo({ top: 0, behavior: "smooth" });
    void Promise.all([
      loadFeedPage(profileId, newTrack, null, false),
      refreshInsights(profileId, newTrack),
    ]);
  };

  const handleSelectSection = (section: SectionMode) => {
    setActiveSection(section);
    if (section !== "playbook") setSelectedPlaybookId(null);
    if (section === "bookmarks" && profileId) {
      void loadBookmarksList(profileId);
    } else if (section === "daily" || section === "radar") {
      void refreshInsights(profileId, activeTrack);
    }
  };

  const handleSelectPlaybook = (playbookId: string) => {
    setSelectedPlaybookId(playbookId);
    setActiveSection("playbook");
    setSelectedTopic("all");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const patchPostEverywhere = useCallback((postId: string, updater: (p: Post) => Post) => {
    setPosts((prev) => prev.map((p) => (p.id === postId ? updater(p) : p)));
    setBookmarks((prev) => prev.map((p) => (p.id === postId ? updater(p) : p)));
    setDailyPulse((prev) =>
      prev ? { ...prev, items: prev.items.map((p) => (p.id === postId ? updater(p) : p)) } : prev
    );
    setPlaybooks((prev) =>
      prev.map((pb) => ({ ...pb, items: pb.items.map((p) => (p.id === postId ? updater(p) : p)) }))
    );
    setExtraPostsById((prev) =>
      prev[postId] ? { ...prev, [postId]: updater(prev[postId]) } : prev
    );
  }, []);

  const handleToggleSave = useCallback(
    (post: Post) => {
      const nextSaved = !post.is_saved;
      patchPostEverywhere(post.id, (p) => ({ ...p, is_saved: nextSaved }));
      setBookmarks((prev) => {
        if (nextSaved) {
          if (prev.some((b) => b.id === post.id)) return prev;
          return [{ ...post, is_saved: true }, ...prev];
        }
        return prev.filter((b) => b.id !== post.id);
      });
      trackImmediate(post.id, nextSaved ? "save" : "unsave");
      showToast(nextSaved ? "Saved to library" : "Removed from library");
    },
    [patchPostEverywhere, trackImmediate, showToast]
  );

  const handleClickSource = useCallback(
    (post: Post) => {
      trackImmediate(post.id, "click_source");
    },
    [trackImmediate]
  );

  const handleSwipeComplete = useCallback(
    (post: Post) => {
      trackImmediate(post.id, "swipe_complete", post.slide_count);
    },
    [trackImmediate]
  );

  const handleRecordDwell = useCallback(
    (postId: string, ms: number) => {
      enqueueEvent(postId, "dwell", ms);
    },
    [enqueueEvent]
  );

  const handlePulseCheckResult = useCallback(
    (post: Post, correct: boolean) => {
      trackImmediate(post.id, correct ? "pulse_check_correct" : "pulse_check_wrong", correct ? 1 : 0);
      showToast(correct ? "Pulse Check passed! Skill Radar updated." : "Reviewed — saved to your learning profile.");
    },
    [trackImmediate, showToast]
  );

  const handleDepthFeedback = useCallback(
    (
      post: Post,
      feedback: Extract<EventType, "depth_too_basic" | "depth_just_right" | "depth_too_deep">
    ) => {
      patchPostEverywhere(post.id, (p) => ({ ...p, user_depth_feedback: feedback }));
      trackImmediate(post.id, feedback);
      if (feedback === "depth_just_right") {
        showToast("Depth locked — keeping this level");
      }
    },
    [patchPostEverywhere, trackImmediate, showToast]
  );

  const handleOpenReader = useCallback(
    (post: Post, startSlide = 0) => {
      setExtraPostsById((prev) => ({ ...prev, [post.id]: post }));
      enqueueEvent(post.id, "impression");
      setReaderState({ postId: post.id, startSlide });
    },
    [enqueueEvent]
  );

  const handleFlipPerspective = useCallback(
    async (twinPostId: string) => {
      setFlippingPerspective(true);
      try {
        const cached =
          posts.find((p) => p.id === twinPostId) ??
          bookmarks.find((p) => p.id === twinPostId) ??
          extraPostsById[twinPostId];
        const twin = cached ?? (await fetchPostById(twinPostId, profileId));
        setExtraPostsById((prev) => ({ ...prev, [twin.id]: twin }));
        setReaderState({ postId: twin.id, startSlide: 0 });
        showToast(
          `Flipped to ${twin.track === "leader" ? "Leader Executive View" : "IC Technical Mechanics"}`
        );
      } catch {
        showToast("Could not load paired perspective.");
      } finally {
        setFlippingPerspective(false);
      }
    },
    [posts, bookmarks, extraPostsById, profileId, showToast]
  );

  const handleGenerateFromUrl = useCallback(
    async (url: string, topic: TopicId | "auto", provider?: LLMProviderId) => {
      const result = await generateDeckFromUrl(profileId, { url, topic, provider });
      const created = [result.ic_post, result.leader_post].filter((p): p is Post => Boolean(p));
      if (created.length > 0) {
        for (const p of created) {
          setExtraPostsById((prev) => ({ ...prev, [p.id]: p }));
        }
        const preferred =
          (activeTrack === "leader" ? result.leader_post : result.ic_post) ?? created[0];
        setPosts((prev) => {
          const matchingTrack = created.filter((p) => p.track === activeTrack);
          if (!matchingTrack.length) return prev;
          const existingIds = new Set(prev.map((x) => x.id));
          return [...matchingTrack.filter((x) => !existingIds.has(x.id)), ...prev];
        });
        setReaderState({ postId: preferred.id, startSlide: 0 });
        showToast(
          result.already_exists
            ? "Loaded existing dual-track deck for this URL"
            : result.engine
            ? `Generated ${created.length} decks via ${result.engine}`
            : `Generated ${created.length} dual-track decks!`
        );
        void refreshInsights(profileId, activeTrack);
      }
      return created;
    },
    [profileId, activeTrack, showToast, refreshInsights]
  );

  const activePlaybook = useMemo(
    () => playbooks.find((pb) => pb.id === selectedPlaybookId) ?? null,
    [playbooks, selectedPlaybookId]
  );

  const activeSourceList = useMemo(() => {
    if (activeSection === "bookmarks") return bookmarks;
    if (activeSection === "playbook") return activePlaybook?.items ?? [];
    if (activeSection === "trending") {
      const hot = posts.filter((p) => p.feed_bucket === "trending");
      return hot.length > 0 ? hot : posts;
    }
    if (activeSection === "recent") {
      return [...posts].sort(
        (a, b) => new Date(b.published_at).getTime() - new Date(a.published_at).getTime()
      );
    }
    return posts;
  }, [activeSection, posts, bookmarks, activePlaybook]);

  const topicCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    const list = activeSection === "bookmarks" ? bookmarks : posts;
    for (const p of list) {
      counts[p.topic] = (counts[p.topic] ?? 0) + 1;
    }
    return counts;
  }, [activeSection, posts, bookmarks]);

  const filteredPosts = useMemo(() => {
    return activeSourceList.filter((post) => {
      if (activeSection === "feed" && selectedTopic !== "all" && post.topic !== selectedTopic)
        return false;
      if (depthFilter !== 0 && post.depth_level !== depthFilter) return false;
      return true;
    });
  }, [activeSourceList, activeSection, selectedTopic, depthFilter]);

  const activeReaderPost = useMemo(() => {
    if (!readerState) return null;
    return (
      extraPostsById[readerState.postId] ??
      posts.find((p) => p.id === readerState.postId) ??
      bookmarks.find((p) => p.id === readerState.postId) ??
      dailyPulse?.items.find((p) => p.id === readerState.postId) ??
      null
    );
  }, [readerState, extraPostsById, posts, bookmarks, dailyPulse]);

  const isLeader = activeTrack === "leader";
  const coreCount = posts.filter((p) => p.feed_bucket === "core").length;
  const crossCount = posts.filter((p) => p.feed_bucket === "cross_skill").length;
  const trendingCount = posts.filter((p) => p.feed_bucket === "trending").length;
  const dailyProgressLabel = dailyPulse
    ? `${dailyPulse.completed_count}/${dailyPulse.total_count}`
    : "0/5";

  return (
    <div className="min-h-screen bg-paper text-ink">
      <Sidebar
        activeSection={activeSection}
        onSelectSection={handleSelectSection}
        selectedTopic={selectedTopic}
        onSelectTopic={setSelectedTopic}
        selectedPlaybookId={selectedPlaybookId}
        onSelectPlaybook={handleSelectPlaybook}
        playbooks={playbooks}
        topicCounts={topicCounts}
        bookmarkCount={bookmarks.length}
        dailyProgressLabel={dailyProgressLabel}
        profile={profile}
        onOpenSearch={() => setSearchOpen(true)}
        onOpenPreferences={() => setShowOnboarding(true)}
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed(true)}
        mobileOpen={mobileNavOpen}
        onCloseMobile={() => setMobileNavOpen(false)}
      />

      <div
        className={`transition-all duration-200 ${sidebarCollapsed ? "lg:pl-0" : "lg:pl-[256px]"}`}
      >
        <HeaderBar
          activeSection={activeSection}
          selectedTopic={selectedTopic}
          activePlaybookTitle={activePlaybook?.title ?? null}
          activeTrack={activeTrack}
          onTrackChange={handleTrackChange}
          viewMode={viewMode}
          onViewModeChange={setViewMode}
          theme={theme}
          onToggleTheme={() => setTheme((t) => (t === "light" ? "dark" : "light"))}
          loading={loadingFeed}
          onRefresh={() =>
            void Promise.all([
              loadFeedPage(profileId, activeTrack, null, false),
              refreshInsights(profileId, activeTrack),
            ])
          }
          onOpenSearch={() => setSearchOpen(true)}
          onOpenPreferences={() => setShowOnboarding(true)}
          llmConfig={llmConfig}
          onOpenLLMSettings={() => {
            if (!llmConfig) {
              void fetchLLMConfig()
                .then((cfg) => {
                  setLlmConfig(cfg);
                  setShowLLMSettings(true);
                })
                .catch(() => showToast("AI settings unavailable — worker starting."));
            } else {
              setShowLLMSettings(true);
            }
          }}
          sidebarCollapsed={sidebarCollapsed}
          onExpandSidebar={() => setSidebarCollapsed(false)}
          onOpenMobileNav={() => setMobileNavOpen(true)}
        />

        <main className="mx-auto max-w-[1320px] px-4 pb-20 pt-7 sm:px-7">
          {activeSection === "daily" && dailyPulse ? (
            <DailyPulseView
              daily={dailyPulse}
              onOpenReader={handleOpenReader}
              onFlipPerspective={handleFlipPerspective}
              onToggleSave={handleToggleSave}
              onClickSource={handleClickSource}
              onSwipeComplete={handleSwipeComplete}
              onDepthFeedback={handleDepthFeedback}
            />
          ) : activeSection === "radar" && skillRadar ? (
            <SkillRadarView
              radar={skillRadar}
              onSelectTopic={(t) => {
                setActiveSection("feed");
                setSelectedTopic(t);
              }}
              onOpenPreferences={() => setShowOnboarding(true)}
            />
          ) : (
            <>
              {/* Playbook Header OR Editorial Hero */}
              {activeSection === "playbook" && activePlaybook ? (
                <section className="mb-7 rounded-jk-lg border border-edge bg-surface p-6 shadow-jk">
                  <div className="flex flex-wrap items-center justify-between gap-4">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className="inline-flex items-center gap-1.5 rounded-full px-3 py-0.5 text-[11px] font-extrabold text-[#141210]"
                          style={{ backgroundColor: activePlaybook.accent_color }}
                        >
                          <BookMarked className="h-3 w-3" />
                          Curated Playbook
                        </span>
                        <span className="inline-flex items-center gap-1 rounded-full border border-edge bg-paper-2 px-2.5 py-0.5 text-[11px] font-bold text-ink-2">
                          <Clock className="h-3 w-3" />
                          ~{activePlaybook.estimated_minutes} min &middot;{" "}
                          {activePlaybook.items.length} decks
                        </span>
                      </div>
                      <h1 className="mt-2.5 text-[30px] font-black tracking-[-0.03em] text-ink">
                        {activePlaybook.title}
                      </h1>
                      <p className="mt-1 max-w-2xl text-[14px] text-ink-2">
                        {activePlaybook.subtitle}
                      </p>
                    </div>
                    <div className="rounded-jk border border-edge bg-paper-2 px-4 py-2.5 text-center">
                      <div className="font-mono text-lg font-black text-ink">
                        {activePlaybook.items.length}
                      </div>
                      <div className="text-[10.5px] font-bold uppercase text-ink-4">Decks</div>
                    </div>
                  </div>
                </section>
              ) : (
                <>
                  <section className="mb-6 grid grid-cols-1 items-start gap-6 xl:grid-cols-12">
                    {/* Left: Editorial Hero */}
                    <div className="xl:col-span-7">
                      <div className="mb-3 flex flex-wrap items-center gap-2.5 text-[12px] font-medium text-ink-3">
                        <span className="inline-flex items-center gap-1.5">
                          <span className="h-2 w-2 rounded-full bg-emerald-500" />
                          Vector-ranked in real time
                        </span>
                        <span className="inline-flex items-center gap-1.5 rounded-full border border-edge bg-field px-2.5 py-0.5 font-semibold text-ink-2 shadow-jk-sm">
                          <Sparkles className="h-3 w-3" />
                          {posts.length * 4} rendered 4:5 slides
                        </span>
                      </div>

                      <div className="flex flex-wrap items-center gap-2.5">
                        <span className="text-[22px] font-extrabold tracking-[-0.02em] text-ink">
                          Quarks Pulse.
                        </span>
                        <span className="rounded-full border border-[#141210]/15 bg-jk-yellow px-2.5 py-0.5 text-[11.5px] font-bold text-[#141210]">
                          Dual-track
                        </span>
                      </div>

                      <h1 className="mt-1 text-[38px] font-black leading-[1.04] tracking-[-0.035em] text-ink sm:text-[46px]">
                        {activeSection === "bookmarks" ? (
                          <>
                            Saved decks,{" "}
                            <span className="inline-block rounded-[6px] bg-jk-yellow px-2 py-0.5 text-[#141210]">
                              ready anytime.
                            </span>
                          </>
                        ) : selectedTopic !== "all" ? (
                          <>
                            {TOPIC_MAP[selectedTopic]?.label},{" "}
                            <span className="inline-block rounded-[6px] bg-jk-yellow px-2 py-0.5 text-[#141210]">
                              distilled.
                            </span>
                          </>
                        ) : (
                          <>
                            AI &amp; Data briefs.
                            <br />
                            Built for{" "}
                            <span className="inline-block rounded-[6px] bg-jk-yellow px-2 py-0.5 text-[#141210]">
                              {isLeader ? "leaders." : "engineers."}
                            </span>
                          </>
                        )}
                      </h1>

                      <p className="mt-3.5 max-w-[560px] text-[14.5px] leading-relaxed text-ink-2">
                        <strong className="font-bold text-ink">
                          {isLeader
                            ? "Cloud Strategy. FinOps. MLOps. AI Governance."
                            : "AI. Data. DevOps/MLOps. AWS · Azure · GCP."}
                        </strong>{" "}
                        Swipeable visual decks with one-click{" "}
                        <strong className="text-ink">IC &harr; Leader</strong> flip, Cloud Stack
                        Translator, Work Toolkits &amp; 30s Pulse Checks.
                      </p>

                      <div className="mt-5 flex flex-wrap items-center gap-2.5">
                        <button
                          type="button"
                          onClick={() => handleSelectSection("daily")}
                          className="inline-flex items-center gap-2 rounded-jk border border-[#141210]/15 bg-jk-yellow px-4 py-2 text-[13px] font-bold text-[#141210] shadow-jk-sm transition hover:brightness-95"
                        >
                          <CalendarCheck2 className="h-4 w-4" />
                          Today&apos;s Daily 5 ({dailyProgressLabel})
                        </button>

                        <button
                          type="button"
                          onClick={() => handleTrackChange(isLeader ? "ic" : "leader")}
                          className="inline-flex items-center gap-2 rounded-jk border border-edge bg-field px-4 py-2 text-[13px] font-bold text-ink shadow-jk-sm transition hover:border-edge-strong"
                        >
                          {isLeader ? (
                            <Code2 className="h-4 w-4" />
                          ) : (
                            <Briefcase className="h-4 w-4" />
                          )}
                          Switch to {isLeader ? "IC Technical" : "Leader Brief"}
                        </button>

                        <button
                          type="button"
                          onClick={() => setShowOnboarding(true)}
                          className="inline-flex items-center gap-2 rounded-jk border border-edge bg-field px-3.5 py-2 text-[13px] font-semibold text-ink-2 shadow-jk-sm transition hover:border-edge-strong hover:text-ink"
                        >
                          <SlidersHorizontal className="h-3.5 w-3.5" />
                          Tune Feed
                        </button>
                      </div>
                    </div>

                    {/* Right: 2x2 Divided Bento Overview */}
                    <div className="overflow-hidden rounded-jk-lg border border-edge bg-surface shadow-jk xl:col-span-5">
                      <div className="flex items-center justify-between border-b border-edge px-4 py-3">
                        <div className="flex items-center gap-2.5">
                          <span className="flex h-7 w-7 items-center justify-center rounded-[7px] bg-ink text-paper">
                            <Sparkles className="h-3.5 w-3.5" />
                          </span>
                          <div className="text-[12.5px]">
                            <strong className="font-bold text-ink">Pulse Workspace</strong>
                            <span className="text-ink-3"> &middot; 60 / 25 / 15 split</span>
                          </div>
                        </div>
                        <button
                          type="button"
                          onClick={() => handleSelectSection("radar")}
                          className="text-ink-3 transition hover:text-ink"
                          aria-label="Open skill radar"
                        >
                          <ArrowRight className="h-4 w-4" />
                        </button>
                      </div>

                      <div className="grid grid-cols-2 divide-x divide-y divide-edge">
                        <button
                          type="button"
                          onClick={() => handleSelectSection("daily")}
                          className="flex items-start justify-between p-4 text-left transition hover:bg-paper-2/70"
                        >
                          <div>
                            <div className="flex items-center gap-1.5">
                              <span className="h-2.5 w-2.5 rounded-[3px] bg-jk-yellow border border-[#141210]/20" />
                              <span className="text-[12px] font-bold text-ink">Daily 5 Ritual</span>
                            </div>
                            <p className="mt-1 text-[11.5px] text-ink-3">
                              {dailyProgressLabel} done &middot; {dailyPulse?.streak_days ?? 0}d streak
                            </p>
                          </div>
                          <CalendarCheck2 className="h-3.5 w-3.5 shrink-0 text-ink-4" />
                        </button>

                        <button
                          type="button"
                          onClick={() => handleSelectSection("radar")}
                          className="flex items-start justify-between p-4 text-left transition hover:bg-paper-2/70"
                        >
                          <div>
                            <div className="flex items-center gap-1.5">
                              <span className="h-2.5 w-2.5 rounded-[3px] bg-jk-blue" />
                              <span className="text-[12px] font-bold text-ink">Skill Radar</span>
                            </div>
                            <p className="mt-1 text-[11.5px] text-ink-3">
                              {skillRadar?.total_decks_completed ?? 0} completed &middot; 7 domains
                            </p>
                          </div>
                          <Radar className="h-3.5 w-3.5 shrink-0 text-ink-4" />
                        </button>

                        <button
                          type="button"
                          onClick={() => handleSelectSection("bookmarks")}
                          className="flex items-start justify-between p-4 text-left transition hover:bg-paper-2/70"
                        >
                          <div>
                            <div className="flex items-center gap-1.5">
                              <span className="h-2.5 w-2.5 rounded-[3px] bg-jk-mint" />
                              <span className="text-[12px] font-bold text-ink">Saved Library</span>
                            </div>
                            <p className="mt-1 text-[11.5px] text-ink-3">
                              {bookmarks.length} bookmarked decks
                            </p>
                          </div>
                          <Bookmark className="h-3.5 w-3.5 shrink-0 text-ink-4" />
                        </button>

                        <button
                          type="button"
                          onClick={() => handleSelectSection("trending")}
                          className="flex items-start justify-between bg-jk-yellow/25 p-4 text-left transition hover:bg-jk-yellow/40"
                        >
                          <div>
                            <div className="flex items-center gap-1.5">
                              <span className="h-2.5 w-2.5 rounded-[3px] bg-jk-orange" />
                              <span className="text-[12px] font-bold text-ink">Feed Mix</span>
                            </div>
                            <p className="mt-1 text-[11.5px] text-ink-3">
                              {coreCount} core &middot; {crossCount} explore &middot; {trendingCount} hot
                            </p>
                          </div>
                          <Flame className="h-3.5 w-3.5 shrink-0 text-ink-3" />
                        </button>
                      </div>
                    </div>
                  </section>

                  {/* JellyKit-Style Universal Drop-Any-URL Studio Box */}
                  {activeSection === "feed" && selectedTopic === "all" && (
                    <section className="mb-7">
                      <UrlToDeckBox
                        activeTrack={activeTrack}
                        llmConfig={llmConfig}
                        onOpenLLMSettings={() => {
                          if (!llmConfig) {
                            void fetchLLMConfig()
                              .then((cfg) => {
                                setLlmConfig(cfg);
                                setShowLLMSettings(true);
                              })
                              .catch(() => showToast("AI settings unavailable — worker starting."));
                          } else {
                            setShowLLMSettings(true);
                          }
                        }}
                        onGenerate={handleGenerateFromUrl}
                      />
                    </section>
                  )}
                </>
              )}

              {/* Compact Filter Strip */}
              <div className="mb-5 flex flex-wrap items-center justify-between gap-3 border-b border-edge pb-4">
                <div className="flex flex-wrap items-center gap-1.5">
                  {(
                    [
                      { value: 0, label: "All Levels" },
                      { value: 1, label: "Foundational" },
                      { value: 2, label: "Practitioner" },
                      { value: 3, label: "Advanced" },
                    ] as const
                  ).map((item) => (
                    <button
                      key={item.value}
                      type="button"
                      onClick={() => setDepthFilter(item.value)}
                      className={`rounded-jk-sm border px-3 py-1 text-[12px] font-semibold transition ${
                        depthFilter === item.value
                          ? "border-ink bg-ink text-paper shadow-jk-sm"
                          : "border-edge bg-field text-ink-2 hover:border-edge-strong hover:text-ink"
                      }`}
                    >
                      {item.label}
                    </button>
                  ))}
                </div>

                <div className="flex items-center gap-2 text-[12px] font-medium text-ink-3">
                  <span>
                    Showing <strong className="font-bold text-ink">{filteredPosts.length}</strong>{" "}
                    {filteredPosts.length === 1 ? "deck" : "decks"}
                  </span>
                  {(selectedTopic !== "all" || depthFilter !== 0) && (
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedTopic("all");
                        setDepthFilter(0);
                      }}
                      className="rounded-jk-sm border border-edge bg-field px-2 py-0.5 text-[11px] font-bold text-ink hover:border-edge-strong"
                    >
                      Clear filters
                    </button>
                  )}
                </div>
              </div>

              {/* Mobile Topic Pills */}
              <div className="mb-5 flex gap-1.5 overflow-x-auto pb-1 no-scrollbar lg:hidden">
                <button
                  type="button"
                  onClick={() => {
                    setActiveSection("feed");
                    setSelectedTopic("all");
                  }}
                  className={`shrink-0 rounded-jk-sm border px-2.5 py-1 text-[11.5px] font-bold ${
                    selectedTopic === "all" && activeSection === "feed"
                      ? "border-ink bg-ink text-paper"
                      : "border-edge bg-field text-ink-2"
                  }`}
                >
                  All Topics
                </button>
                {TOPICS.map((t) => (
                  <button
                    key={t.id}
                    type="button"
                    onClick={() => {
                      setActiveSection("feed");
                      setSelectedTopic(selectedTopic === t.id ? "all" : t.id);
                    }}
                    className={`inline-flex shrink-0 items-center gap-1.5 rounded-jk-sm border px-2.5 py-1 text-[11.5px] font-bold ${
                      selectedTopic === t.id
                        ? "border-ink bg-ink text-paper"
                        : "border-edge bg-field text-ink-2"
                    }`}
                  >
                    <span
                      className="h-2.5 w-2.5 rounded-[3px]"
                      style={{ backgroundColor: t.pastelBg }}
                    />
                    {t.shortLabel}
                  </button>
                ))}
              </div>

              {/* Cards Grid / Stream */}
              {booting ||
              (activeSection !== "bookmarks" && loadingFeed && posts.length === 0) ||
              (activeSection === "bookmarks" && loadingBookmarks) ? (
                <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
                  {[1, 2, 3, 4, 5, 6].map((i) => (
                    <div
                      key={i}
                      className="animate-pulse overflow-hidden rounded-jk-lg border border-edge bg-surface p-2.5 shadow-jk"
                    >
                      <div className="aspect-[4/5] w-full rounded-jk bg-surface-2" />
                      <div className="space-y-2 p-2 pt-3">
                        <div className="h-3.5 w-24 rounded bg-surface-2" />
                        <div className="h-4 w-5/6 rounded bg-surface-2" />
                        <div className="h-3 w-full rounded bg-surface-2" />
                      </div>
                    </div>
                  ))}
                </div>
              ) : feedError && activeSection !== "bookmarks" ? (
                <div className="rounded-jk-lg border border-red-500/30 bg-surface p-10 text-center shadow-jk">
                  <p className="text-base font-bold text-ink">Could not load your feed</p>
                  <p className="mt-1 text-xs text-ink-3">{feedError}</p>
                  <button
                    type="button"
                    onClick={() => void loadFeedPage(profileId, activeTrack, null, false)}
                    className="mt-5 rounded-jk bg-ink px-5 py-2.5 text-xs font-bold text-paper"
                  >
                    Retry
                  </button>
                </div>
              ) : filteredPosts.length === 0 ? (
                <div className="rounded-jk-lg border border-edge bg-surface p-12 text-center shadow-jk">
                  <Bookmark className="mx-auto h-9 w-9 text-ink-4" />
                  <h2 className="mt-3 text-base font-extrabold text-ink">
                    {activeSection === "bookmarks"
                      ? "Your Saved Library is empty"
                      : "No decks match these filters"}
                  </h2>
                  <p className="mx-auto mt-1 max-w-md text-xs leading-relaxed text-ink-3">
                    {activeSection === "bookmarks"
                      ? "Tap the bookmark icon on any carousel deck to keep it in your reference library."
                      : "Reset your topic or depth filter to view all personalized visual briefs."}
                  </p>
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedTopic("all");
                      setDepthFilter(0);
                      setActiveSection("feed");
                    }}
                    className="mt-5 rounded-jk border border-[#141210]/15 bg-jk-yellow px-5 py-2 text-xs font-bold text-[#141210] shadow-jk-sm"
                  >
                    {activeSection === "bookmarks" ? "Browse Feed" : "Reset Filters"}
                  </button>
                </div>
              ) : viewMode === "grid" ? (
                <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
                  {filteredPosts.map((post) => (
                    <FeedGridCard
                      key={post.id}
                      post={post}
                      registerElement={activeSection === "feed" ? registerPostElement : undefined}
                      onOpenReader={handleOpenReader}
                      onFlipPerspective={handleFlipPerspective}
                      onToggleSave={handleToggleSave}
                      onClickSource={handleClickSource}
                      onSwipeComplete={handleSwipeComplete}
                      onDepthFeedback={handleDepthFeedback}
                    />
                  ))}
                </div>
              ) : (
                <div className="mx-auto max-w-[940px] space-y-6">
                  {filteredPosts.map((post) => (
                    <StreamPostCard
                      key={post.id}
                      post={post}
                      registerElement={activeSection === "feed" ? registerPostElement : undefined}
                      onOpenReader={handleOpenReader}
                      onFlipPerspective={handleFlipPerspective}
                      onToggleSave={handleToggleSave}
                      onClickSource={handleClickSource}
                      onSwipeComplete={handleSwipeComplete}
                      onDepthFeedback={handleDepthFeedback}
                    />
                  ))}
                </div>
              )}

              {activeSection === "feed" && filteredPosts.length > 0 && (
                <div ref={loadMoreRef} className="mt-10 flex justify-center">
                  {loadingMore ? (
                    <div className="inline-flex items-center gap-2 rounded-full border border-edge bg-surface px-4 py-2 text-xs font-semibold text-ink-2 shadow-jk-sm">
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      Loading more visual decks...
                    </div>
                  ) : hasMore ? (
                    <button
                      type="button"
                      onClick={() => void loadFeedPage(profileId, activeTrack, nextCursor, true)}
                      className="rounded-jk border border-edge bg-field px-5 py-2.5 text-xs font-bold text-ink shadow-jk-sm transition hover:border-edge-strong"
                    >
                      Load More Briefs
                    </button>
                  ) : (
                    <span className="rounded-full border border-edge bg-surface px-4 py-1.5 text-xs font-medium text-ink-3 shadow-jk-sm">
                      You&apos;re caught up on the {isLeader ? "Leader Brief" : "IC Technical"} track.
                    </span>
                  )}
                </div>
              )}
            </>
          )}
        </main>
      </div>

      {/* Ctrl+K Command Palette */}
      <CommandPalette
        open={searchOpen}
        posts={posts}
        activeTrack={activeTrack}
        onClose={() => setSearchOpen(false)}
        onSelectPost={(post) => handleOpenReader(post, 0)}
        onSwitchTrack={handleTrackChange}
      />

      {/* Supercharged Deck Reader Modal */}
      {activeReaderPost && readerState && (
        <DeckReaderModal
          post={activeReaderPost}
          initialSlide={readerState.startSlide}
          flipping={flippingPerspective}
          onClose={() => setReaderState(null)}
          onFlipPerspective={handleFlipPerspective}
          onToggleSave={handleToggleSave}
          onClickSource={handleClickSource}
          onSwipeComplete={handleSwipeComplete}
          onRecordDwell={handleRecordDwell}
          onPulseCheckResult={handlePulseCheckResult}
          onDepthFeedback={handleDepthFeedback}
        />
      )}

      {/* AI Model / Provider Settings Modal */}
      {showLLMSettings && llmConfig && (
        <LLMSettingsModal
          config={llmConfig}
          onClose={() => setShowLLMSettings(false)}
          onSaved={(updated) => {
            setLlmConfig(updated);
            const label =
              updated.providers[updated.active_provider]?.short_label ?? updated.active_provider;
            showToast(`AI Engine updated → ${label} (${updated.active_model})`);
          }}
        />
      )}

      {/* Onboarding / Preferences Modal */}
      {showOnboarding && (
        <OnboardingModal
          initialTrack={profile?.track ?? activeTrack}
          initialTopics={
            profile?.focus_topics ?? ["ai_engineering", "data_engineering", "system_design"]
          }
          initialDepth={profile?.depth_level ?? 2}
          dismissible={Boolean(profile)}
          onClose={() => setShowOnboarding(false)}
          onComplete={handleCompleteOnboarding}
        />
      )}

      {/* Toast Notification */}
      {toast && (
        <div className="pointer-events-none fixed bottom-6 left-1/2 z-50 -translate-x-1/2">
          <div className="rounded-full border border-ink/15 bg-ink px-4 py-2 text-xs font-bold text-paper shadow-jk-lg">
            {toast}
          </div>
        </div>
      )}
    </div>
  );
}
