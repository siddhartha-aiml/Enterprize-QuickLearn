import { useEffect, useRef, useState } from "react";
import {
  ArrowLeftRight,
  Bookmark,
  BookOpen,
  Check,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Cloud,
  Compass,
  Copy,
  Download,
  ExternalLink,
  Flame,
  HelpCircle,
  Loader2,
  Share2,
  Wrench,
  X,
  XCircle,
} from "lucide-react";
import { getPostPdfExportUrl } from "@/lib/api";
import {
  DEPTH_LABELS,
  TOPIC_MAP,
  formatRelativeTime,
  type EventType,
  type Post,
} from "@/types/pulse";

interface DeckReaderModalProps {
  post: Post;
  initialSlide?: number;
  flipping?: boolean;
  onFlipPerspective?: (twinPostId: string) => void;
  onClose: () => void;
  onToggleSave: (post: Post) => void;
  onClickSource: (post: Post) => void;
  onSwipeComplete: (post: Post) => void;
  onRecordDwell: (postId: string, ms: number) => void;
  onPulseCheckResult: (post: Post, isCorrect: boolean) => void;
  onDepthFeedback: (
    post: Post,
    feedback: Extract<EventType, "depth_too_basic" | "depth_just_right" | "depth_too_deep">
  ) => void;
}

type ReaderTab = "brief" | "toolkit" | "quiz";
type CloudTab = "aws" | "azure" | "gcp";

export function DeckReaderModal({
  post,
  initialSlide = 0,
  flipping = false,
  onFlipPerspective,
  onClose,
  onToggleSave,
  onClickSource,
  onSwipeComplete,
  onRecordDwell,
  onPulseCheckResult,
  onDepthFeedback,
}: DeckReaderModalProps) {
  const [slideIdx, setSlideIdx] = useState(initialSlide);
  const [activeTab, setActiveTab] = useState<ReaderTab>("brief");
  const [cloudTab, setCloudTab] = useState<CloudTab>("aws");
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [checkedItems, setCheckedItems] = useState<Record<number, boolean>>({});
  const [selectedOption, setSelectedOption] = useState<number | null>(null);

  const openedAtRef = useRef<number>(performance.now());
  const completedRef = useRef<boolean>(false);
  const totalSlides = post.slides.length;

  // Reset per-post state when flipping perspective to the opposite track's twin
  useEffect(() => {
    setSlideIdx(0);
    setSelectedOption(null);
    completedRef.current = false;
    openedAtRef.current = performance.now();

    try {
      const savedChecks = window.localStorage.getItem(`quarks-checklist-${post.id}`);
      setCheckedItems(savedChecks ? JSON.parse(savedChecks) : {});
    } catch {
      setCheckedItems({});
    }

    return () => {
      const elapsed = Math.round(performance.now() - openedAtRef.current);
      if (elapsed >= 1000) {
        onRecordDwell(post.id, elapsed);
      }
    };
  }, [post.id, onRecordDwell]);

  const goTo = (nextIdx: number) => {
    const clamped = Math.max(0, Math.min(totalSlides - 1, nextIdx));
    setSlideIdx(clamped);
    if (clamped >= totalSlides - 1 && totalSlides > 1 && !completedRef.current) {
      completedRef.current = true;
      onSwipeComplete(post);
    }
  };

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
      if (e.key === "ArrowRight") goTo(slideIdx + 1);
      if (e.key === "ArrowLeft") goTo(slideIdx - 1);
      if (
        e.key.toLowerCase() === "s" &&
        !e.metaKey &&
        !e.ctrlKey &&
        document.activeElement?.tagName !== "INPUT"
      ) {
        onToggleSave(post);
      }
      if (
        e.key.toLowerCase() === "f" &&
        !e.metaKey &&
        !e.ctrlKey &&
        post.twin_post_id &&
        onFlipPerspective
      ) {
        onFlipPerspective(post.twin_post_id);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [slideIdx, post, onClose, onToggleSave, onFlipPerspective]);

  const copyText = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      window.setTimeout(() => setCopiedId((cur) => (cur === id ? null : cur)), 1800);
    } catch {
      // clipboard unavailable
    }
  };

  const toggleChecklistItem = (idx: number) => {
    setCheckedItems((prev) => {
      const next = { ...prev, [idx]: !prev[idx] };
      try {
        window.localStorage.setItem(`quarks-checklist-${post.id}`, JSON.stringify(next));
      } catch {
        // ignore
      }
      return next;
    });
  };

  const handleSelectQuizOption = (idx: number) => {
    if (selectedOption !== null) return;
    const quiz = post.metadata?.pulse_check;
    if (!quiz) return;
    setSelectedOption(idx);
    onPulseCheckResult(post, idx === quiz.correct_index);
  };

  const currentSlide = post.slides[slideIdx] ?? post.slides[0];
  const topicMeta = TOPIC_MAP[post.topic];
  const depthLabel = DEPTH_LABELS[post.depth_level] ?? "Practitioner";
  const toolkit = post.metadata?.toolkit;
  const cloudMap = post.metadata?.cloud_map;
  const quiz = post.metadata?.pulse_check;
  const activeCloudInfo = cloudMap?.[cloudTab];

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-3 backdrop-blur-[4px] sm:p-5"
      onClick={onClose}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="relative flex max-h-[94vh] w-full max-w-[1140px] flex-col overflow-hidden rounded-jk-lg border border-edge-strong bg-surface shadow-jk-xl"
      >
        {/* Top Utility Strip: Flip Perspective + Export PDF + Close */}
        <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-edge bg-paper-2/90 px-4 py-2.5 sm:px-5">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className="rounded-jk-sm px-2.5 py-0.5 text-[11px] font-bold text-[#141210]"
              style={{ backgroundColor: topicMeta?.pastelBg ?? "#f6dc84" }}
            >
              {topicMeta?.label ?? post.topic}
            </span>
            <span className="rounded-jk-sm border border-edge bg-field px-2 py-0.5 text-[11px] font-semibold text-ink-2">
              {depthLabel}
            </span>
            <span className="rounded-jk-sm bg-ink px-2 py-0.5 text-[10.5px] font-bold text-paper">
              {post.track === "ic" ? "IC Technical" : "Leader Executive"}
            </span>
          </div>

          <div className="flex items-center gap-2">
            {/* Signature Feature #1: Flip Perspective (IC <-> Leader) */}
            {post.twin_post_id && onFlipPerspective && (
              <button
                type="button"
                disabled={flipping}
                onClick={() => onFlipPerspective(post.twin_post_id!)}
                className="inline-flex items-center gap-1.5 rounded-jk-sm border border-[#141210]/15 bg-jk-yellow px-3 py-1.5 text-[12px] font-bold text-[#141210] shadow-jk-sm transition hover:brightness-95 disabled:opacity-60"
              >
                {flipping ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <ArrowLeftRight className="h-3.5 w-3.5" />
                )}
                Flip to {post.track === "ic" ? "Leader View" : "IC Mechanics"}
              </button>
            )}

            {/* Signature Feature #2: Export Deck as PDF */}
            <a
              href={getPostPdfExportUrl(post.id)}
              download
              className="inline-flex items-center gap-1.5 rounded-jk-sm border border-edge bg-field px-2.5 py-1.5 text-[12px] font-bold text-ink shadow-jk-sm transition hover:border-edge-strong"
            >
              <Download className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Export PDF</span>
            </a>

            <button
              type="button"
              onClick={onClose}
              aria-label="Close deck reader"
              className="flex h-8 w-8 items-center justify-center rounded-jk-sm border border-edge bg-field text-ink-2 shadow-jk-sm transition hover:border-edge-strong hover:text-ink"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Main Split Body */}
        <div className="grid min-h-0 flex-1 grid-cols-1 overflow-y-auto lg:grid-cols-12 lg:overflow-hidden">
          {/* Left: Crisp Unobstructed Slide Stage */}
          <div className="flex flex-col items-center justify-center border-b border-edge bg-paper-2/60 p-4 sm:p-6 lg:col-span-6 lg:border-b-0 lg:border-r">
            <div className="relative w-full max-w-[430px] overflow-hidden rounded-jk border border-edge shadow-jk-lg">
              {currentSlide && (
                <img
                  src={currentSlide.image_url}
                  alt={currentSlide.alt_text}
                  className="aspect-[4/5] w-full object-cover"
                />
              )}

              {slideIdx > 0 && (
                <button
                  type="button"
                  aria-label="Previous slide"
                  onClick={() => goTo(slideIdx - 1)}
                  className="absolute left-3 top-1/2 flex h-9 w-9 -translate-y-1/2 items-center justify-center rounded-full border border-edge bg-field/95 text-ink shadow-jk transition hover:bg-field"
                >
                  <ChevronLeft className="h-5 w-5" />
                </button>
              )}
              {slideIdx < totalSlides - 1 && (
                <button
                  type="button"
                  aria-label="Next slide"
                  onClick={() => goTo(slideIdx + 1)}
                  className="absolute right-3 top-1/2 flex h-9 w-9 -translate-y-1/2 items-center justify-center rounded-full border border-edge bg-field/95 text-ink shadow-jk transition hover:bg-field"
                >
                  <ChevronRight className="h-5 w-5" />
                </button>
              )}
            </div>

            {totalSlides > 1 && (
              <div className="mt-3.5 flex w-full max-w-[430px] items-center justify-center gap-2.5">
                {post.slides.map((slide, idx) => (
                  <button
                    key={slide.id}
                    type="button"
                    onClick={() => goTo(idx)}
                    className={`relative h-14 w-12 overflow-hidden rounded-[6px] border-2 transition-all ${
                      idx === slideIdx
                        ? "scale-105 border-ink shadow-jk-sm"
                        : "border-transparent opacity-60 hover:opacity-95"
                    }`}
                  >
                    <img
                      src={slide.image_url}
                      alt={`Slide ${idx + 1}`}
                      className="h-full w-full object-cover"
                    />
                  </button>
                ))}
              </div>
            )}

            <div className="mt-3 hidden items-center justify-center gap-2 text-[10.5px] text-ink-4 lg:flex">
              <kbd className="jk-kbd">&larr;</kbd>
              <kbd className="jk-kbd">&rarr;</kbd>
              <span>slides</span>
              <kbd className="jk-kbd">F</kbd>
              <span>flip track</span>
              <kbd className="jk-kbd">S</kbd>
              <span>save</span>
              <kbd className="jk-kbd">Esc</kbd>
              <span>close</span>
            </div>
          </div>

          {/* Right: 3-Tab Utility Companion Panel */}
          <div className="flex min-h-0 flex-col lg:col-span-6">
            {/* Tab Bar */}
            <div className="grid shrink-0 grid-cols-3 gap-1 border-b border-edge bg-paper-2/50 p-2">
              {(
                [
                  { id: "brief", label: "Brief & Cloud", icon: BookOpen },
                  { id: "toolkit", label: "Work Toolkit", icon: Wrench },
                  { id: "quiz", label: "30s Pulse Check", icon: HelpCircle },
                ] as const
              ).map((tab) => {
                const Icon = tab.icon;
                const active = activeTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setActiveTab(tab.id)}
                    className={`inline-flex items-center justify-center gap-1.5 rounded-jk-sm px-2.5 py-2 text-[12px] font-bold transition ${
                      active
                        ? "bg-ink text-paper shadow-jk-sm"
                        : "text-ink-2 hover:bg-surface-2 hover:text-ink"
                    }`}
                  >
                    <Icon className="h-3.5 w-3.5" />
                    <span>{tab.label}</span>
                  </button>
                );
              })}
            </div>

            {/* Scrollable Tab Content */}
            <div className="flex-1 overflow-y-auto p-5 sm:p-6">
              {/* TAB 1: BRIEF & AWS/AZURE/GCP TRANSLATOR */}
              {activeTab === "brief" && (
                <div className="space-y-4">
                  <div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      {post.feed_bucket === "trending" && (
                        <span className="inline-flex items-center gap-1 rounded-jk-sm bg-jk-orange px-2 py-0.5 text-[10.5px] font-bold text-[#141210]">
                          <Flame className="h-3 w-3" />
                          Trending
                        </span>
                      )}
                      {post.feed_bucket === "cross_skill" && (
                        <span className="inline-flex items-center gap-1 rounded-jk-sm bg-jk-cyan px-2 py-0.5 text-[10.5px] font-bold text-[#141210]">
                          <Compass className="h-3 w-3" />
                          Cross-Skill
                        </span>
                      )}
                      <span className="text-[11.5px] font-medium text-ink-4">
                        Published {formatRelativeTime(post.published_at)}
                      </span>
                    </div>

                    <h2 className="mt-2 text-[20px] font-extrabold leading-snug tracking-[-0.02em] text-ink">
                      {post.title}
                    </h2>
                    <p className="mt-2.5 text-[13.5px] leading-relaxed text-ink-2">{post.caption}</p>

                    {post.tags.length > 0 && (
                      <div className="mt-3 flex flex-wrap gap-1.5">
                        {post.tags.map((tag) => (
                          <span
                            key={tag}
                            className="rounded-jk-sm border border-edge bg-paper-2 px-2 py-0.5 font-mono text-[11px] text-ink-3"
                          >
                            #{tag}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Feature #3: Interactive AWS <-> Azure <-> GCP Stack Translator */}
                  {cloudMap && (
                    <div className="rounded-jk border border-edge bg-paper-2/75 p-4">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span className="flex h-6 w-6 items-center justify-center rounded-[6px] bg-jk-cyan text-[#141210]">
                            <Cloud className="h-3.5 w-3.5" />
                          </span>
                          <span className="text-[12px] font-extrabold text-ink">
                            Cloud Stack Translator
                          </span>
                        </div>

                        <div className="flex items-center gap-1 rounded-jk-sm border border-edge bg-field p-0.5">
                          {(["aws", "azure", "gcp"] as const).map((provider) => (
                            <button
                              key={provider}
                              type="button"
                              onClick={() => setCloudTab(provider)}
                              className={`rounded-[4px] px-2.5 py-0.5 text-[11px] font-bold uppercase transition ${
                                cloudTab === provider
                                  ? "bg-ink text-paper"
                                  : "text-ink-3 hover:text-ink"
                              }`}
                            >
                              {provider}
                            </button>
                          ))}
                        </div>
                      </div>

                      {activeCloudInfo && (
                        <div className="mt-3 rounded-jk-sm border border-edge bg-field p-3">
                          <div className="font-mono text-[12px] font-bold text-ink">
                            {activeCloudInfo.service}
                          </div>
                          <p className="mt-1 text-[12px] leading-relaxed text-ink-2">
                            {activeCloudInfo.notes}
                          </p>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Original Source Card */}
                  <a
                    href={post.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    onClick={() => onClickSource(post)}
                    className="flex items-center justify-between gap-3 rounded-jk border border-edge bg-field p-3.5 shadow-jk-sm transition hover:border-edge-strong"
                  >
                    <div className="min-w-0">
                      <div className="text-[10px] font-bold uppercase tracking-wider text-ink-4">
                        Original Paper / Engineering Article
                      </div>
                      <div className="mt-0.5 truncate text-xs font-bold text-ink">
                        {post.source_title}
                      </div>
                    </div>
                    <ExternalLink className="h-4 w-4 shrink-0 text-ink-2" />
                  </a>
                </div>
              )}

              {/* TAB 2: TAKE-IT-TO-WORK UTILITY TOOLKIT */}
              {activeTab === "toolkit" && (
                <div className="space-y-4">
                  {/* One-click Slack / Notion Exec Brief */}
                  {toolkit?.exec_brief && (
                    <div className="rounded-jk border border-edge bg-jk-yellow/20 p-3.5">
                      <div className="flex items-center justify-between gap-2">
                        <div>
                          <div className="text-[12.5px] font-extrabold text-ink">
                            Shareable Slack / Notion Brief
                          </div>
                          <p className="text-[11px] text-ink-3">
                            Ready-to-paste summary + takeaways + source link for your team channel.
                          </p>
                        </div>
                        <button
                          type="button"
                          onClick={() => void copyText("exec", toolkit.exec_brief!)}
                          className="inline-flex shrink-0 items-center gap-1.5 rounded-jk-sm bg-ink px-3 py-1.5 text-[11.5px] font-bold text-paper shadow-jk-sm hover:opacity-90"
                        >
                          {copiedId === "exec" ? (
                            <>
                              <Check className="h-3.5 w-3.5" />
                              Copied!
                            </>
                          ) : (
                            <>
                              <Share2 className="h-3.5 w-3.5" />
                              Copy Brief
                            </>
                          )}
                        </button>
                      </div>
                    </div>
                  )}

                  {/* Copyable Starter Code / Config Snippet */}
                  {toolkit?.starter_snippet && (
                    <div className="overflow-hidden rounded-jk border border-edge bg-field">
                      <div className="flex items-center justify-between border-b border-edge bg-paper-2 px-3.5 py-2">
                        <div className="flex items-center gap-2">
                          <span className="rounded bg-surface-2 px-1.5 py-0.5 font-mono text-[10px] font-bold uppercase text-ink-2">
                            {toolkit.starter_snippet.language}
                          </span>
                          <span className="text-[12px] font-bold text-ink">
                            {toolkit.starter_snippet.title}
                          </span>
                        </div>
                        <button
                          type="button"
                          onClick={() => void copyText("snippet", toolkit.starter_snippet!.code)}
                          className="inline-flex items-center gap-1 rounded-jk-sm border border-edge bg-field px-2 py-1 text-[11px] font-bold text-ink-2 hover:border-edge-strong hover:text-ink"
                        >
                          {copiedId === "snippet" ? (
                            <>
                              <Check className="h-3 w-3 text-emerald-600" />
                              Copied
                            </>
                          ) : (
                            <>
                              <Copy className="h-3 w-3" />
                              Copy
                            </>
                          )}
                        </button>
                      </div>
                      <pre className="overflow-x-auto bg-[#181715] p-3.5 font-mono text-[11.5px] leading-relaxed text-[#f3efe8]">
                        <code>{toolkit.starter_snippet.code}</code>
                      </pre>
                    </div>
                  )}

                  {/* Interactive Production Readiness Checklist */}
                  {toolkit?.checklist && toolkit.checklist.length > 0 && (
                    <div className="rounded-jk border border-edge bg-field p-4">
                      <div className="mb-2.5 flex items-center justify-between">
                        <span className="text-[12.5px] font-extrabold text-ink">
                          Production Readiness Checklist
                        </span>
                        <span className="font-mono text-[11px] font-semibold text-ink-3">
                          {Object.values(checkedItems).filter(Boolean).length}/
                          {toolkit.checklist.length} done
                        </span>
                      </div>
                      <div className="space-y-2">
                        {toolkit.checklist.map((item, idx) => {
                          const done = Boolean(checkedItems[idx]);
                          return (
                            <button
                              key={idx}
                              type="button"
                              onClick={() => toggleChecklistItem(idx)}
                              className={`flex w-full items-start gap-2.5 rounded-jk-sm border p-2.5 text-left text-[12px] transition ${
                                done
                                  ? "border-emerald-500/30 bg-jk-mint/30 text-ink-2 line-through"
                                  : "border-edge bg-paper-2/50 text-ink hover:border-edge-strong"
                              }`}
                            >
                              <span
                                className={`mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-[4px] border ${
                                  done
                                    ? "border-ink bg-ink text-paper"
                                    : "border-edge-strong bg-field"
                                }`}
                              >
                                {done && <Check className="h-3 w-3 stroke-[3]" />}
                              </span>
                              <span className="leading-snug">{item}</span>
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  {/* Architecture / Leadership Review Questions */}
                  {toolkit?.review_questions && toolkit.review_questions.length > 0 && (
                    <div className="rounded-jk border border-edge bg-paper-2/60 p-4">
                      <div className="text-[12.5px] font-extrabold text-ink">
                        {post.track === "leader"
                          ? "Questions to Ask Your Engineering Team"
                          : "Design Review & Interview Prompts"}
                      </div>
                      <ul className="mt-2 space-y-2">
                        {toolkit.review_questions.map((q, idx) => (
                          <li key={idx} className="flex items-start gap-2 text-[12px] text-ink-2">
                            <span className="mt-0.5 font-mono text-[11px] font-bold text-ink-4">
                              0{idx + 1}.
                            </span>
                            <span className="leading-relaxed">{q}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {/* TAB 3: 30-SECOND PULSE CHECK SCENARIO */}
              {activeTab === "quiz" && quiz && (
                <div className="space-y-4">
                  <div className="rounded-jk border border-edge bg-paper-2/80 p-4">
                    <span className="inline-flex items-center gap-1 rounded-jk-sm bg-jk-yellow px-2 py-0.5 text-[10.5px] font-bold text-[#141210]">
                      30-Second Active Recall
                    </span>
                    <h3 className="mt-2.5 text-[15px] font-extrabold leading-snug text-ink">
                      {quiz.scenario}
                    </h3>
                  </div>

                  <div className="space-y-2">
                    {quiz.options.map((opt, idx) => {
                      const answered = selectedOption !== null;
                      const isPicked = selectedOption === idx;
                      const isCorrect = idx === quiz.correct_index;

                      let btnStyle =
                        "border-edge bg-field text-ink hover:border-edge-strong hover:bg-paper-2/50";
                      if (answered) {
                        if (isCorrect) {
                          btnStyle = "border-emerald-600/50 bg-jk-mint/55 text-[#141210] font-bold";
                        } else if (isPicked && !isCorrect) {
                          btnStyle = "border-red-500/50 bg-jk-coral/45 text-[#141210]";
                        } else {
                          btnStyle = "border-edge bg-paper-2/40 text-ink-3 opacity-70";
                        }
                      }

                      return (
                        <button
                          key={idx}
                          type="button"
                          disabled={answered}
                          onClick={() => handleSelectQuizOption(idx)}
                          className={`flex w-full items-start gap-3 rounded-jk border p-3.5 text-left text-[12.5px] leading-snug transition ${btnStyle}`}
                        >
                          <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-[5px] border border-edge bg-surface font-mono text-[11px] font-bold text-ink">
                            {String.fromCharCode(65 + idx)}
                          </span>
                          <span className="flex-1">{opt}</span>
                          {answered && isCorrect && (
                            <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-700" />
                          )}
                          {answered && isPicked && !isCorrect && (
                            <XCircle className="h-4 w-4 shrink-0 text-red-700" />
                          )}
                        </button>
                      );
                    })}
                  </div>

                  {selectedOption !== null && (
                    <div
                      className={`rounded-jk border p-4 text-[12.5px] leading-relaxed ${
                        selectedOption === quiz.correct_index
                          ? "border-emerald-600/30 bg-jk-mint/35 text-ink"
                          : "border-amber-600/30 bg-jk-yellow/35 text-ink"
                      }`}
                    >
                      <div className="font-extrabold">
                        {selectedOption === quiz.correct_index
                          ? "Spot on! Skill Radar updated."
                          : "Good catch — here's the production takeaway:"}
                      </div>
                      <p className="mt-1 text-ink-2">{quiz.explanation}</p>
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Bottom Sticky Bar: Depth Calibrator + Save */}
            <div className="shrink-0 border-t border-edge bg-paper-2/70 px-5 py-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2.5">
                <div className="flex items-center gap-1 rounded-jk-sm border border-edge bg-field p-0.5">
                  {(
                    [
                      { id: "depth_too_basic", label: "Too basic" },
                      { id: "depth_just_right", label: "Just right" },
                      { id: "depth_too_deep", label: "Too deep" },
                    ] as const
                  ).map((btn) => {
                    const active = post.user_depth_feedback === btn.id;
                    return (
                      <button
                        key={btn.id}
                        type="button"
                        onClick={() => onDepthFeedback(post, btn.id)}
                        className={`rounded-[4px] px-2.5 py-1 text-[11px] font-bold transition ${
                          active
                            ? "bg-ink text-paper shadow-jk-sm"
                            : "text-ink-3 hover:bg-surface-2 hover:text-ink"
                        }`}
                      >
                        {btn.label}
                      </button>
                    );
                  })}
                </div>

                <button
                  type="button"
                  onClick={() => onToggleSave(post)}
                  className={`inline-flex items-center gap-1.5 rounded-jk-sm border px-4 py-1.5 text-[12px] font-bold shadow-jk-sm transition ${
                    post.is_saved
                      ? "border-[#141210]/15 bg-jk-yellow text-[#141210]"
                      : "border-ink bg-ink text-paper hover:opacity-90"
                  }`}
                >
                  <Bookmark className={`h-3.5 w-3.5 ${post.is_saved ? "fill-current" : ""}`} />
                  {post.is_saved ? "Saved" : "Save Deck"}
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
