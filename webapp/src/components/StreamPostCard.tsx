import { useEffect, useRef, useState } from "react";
import {
  ArrowLeftRight,
  Bookmark,
  ChevronLeft,
  ChevronRight,
  Compass,
  ExternalLink,
  Flame,
  Maximize2,
} from "lucide-react";
import {
  DEPTH_LABELS,
  TOPIC_MAP,
  formatRelativeTime,
  type EventType,
  type Post,
} from "@/types/pulse";

interface StreamPostCardProps {
  post: Post;
  registerElement?: (postId: string, el: HTMLElement | null) => void;
  onOpenReader: (post: Post, startSlide?: number) => void;
  onFlipPerspective?: (twinPostId: string) => void;
  onToggleSave: (post: Post) => void;
  onClickSource: (post: Post) => void;
  onSwipeComplete: (post: Post) => void;
  onDepthFeedback: (
    post: Post,
    feedback: Extract<EventType, "depth_too_basic" | "depth_just_right" | "depth_too_deep">
  ) => void;
}

export function StreamPostCard({
  post,
  registerElement,
  onOpenReader,
  onFlipPerspective,
  onToggleSave,
  onClickSource,
  onSwipeComplete,
  onDepthFeedback,
}: StreamPostCardProps) {
  const cardRef = useRef<HTMLElement | null>(null);
  const [slideIdx, setSlideIdx] = useState(0);
  const completedRef = useRef(false);
  const totalSlides = post.slides.length;

  useEffect(() => {
    if (!registerElement) return;
    registerElement(post.id, cardRef.current);
    return () => registerElement(post.id, null);
  }, [post.id, registerElement]);

  const goTo = (nextIdx: number) => {
    const clamped = Math.max(0, Math.min(totalSlides - 1, nextIdx));
    setSlideIdx(clamped);
    if (clamped >= totalSlides - 1 && totalSlides > 1 && !completedRef.current) {
      completedRef.current = true;
      onSwipeComplete(post);
    }
  };

  const currentSlide = post.slides[slideIdx] ?? post.slides[0];
  const topicMeta = TOPIC_MAP[post.topic];
  const depthLabel = DEPTH_LABELS[post.depth_level] ?? "Practitioner";

  return (
    <article
      ref={cardRef}
      data-post-id={post.id}
      className="overflow-hidden rounded-jk-lg border border-edge bg-surface shadow-jk"
    >
      <div className="grid grid-cols-1 lg:grid-cols-12">
        {/* Left: Carousel + Filmstrip */}
        <div className="border-b border-edge bg-paper-2/70 p-4 lg:col-span-6 lg:border-b-0 lg:border-r">
          <div className="group relative aspect-[4/5] w-full overflow-hidden rounded-jk border border-edge bg-surface-2 shadow-jk-sm">
            {currentSlide && (
              <img
                src={currentSlide.image_url}
                alt={currentSlide.alt_text}
                loading="lazy"
                onClick={() => onOpenReader(post, slideIdx)}
                className="h-full w-full cursor-pointer object-cover"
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

            <button
              type="button"
              onClick={() => onOpenReader(post, slideIdx)}
              className="absolute bottom-3 right-3 inline-flex items-center gap-1.5 rounded-jk-sm border border-[#141210]/15 bg-jk-yellow px-2.5 py-1 text-[11px] font-bold text-[#141210] opacity-0 shadow-jk-sm transition group-hover:opacity-100"
            >
              <Maximize2 className="h-3 w-3" />
              Expand
            </button>
          </div>

          {totalSlides > 1 && (
            <div className="mt-3 grid grid-cols-4 gap-2">
              {post.slides.map((slide, idx) => (
                <button
                  key={slide.id}
                  type="button"
                  onClick={() => goTo(idx)}
                  className={`relative aspect-[4/5] overflow-hidden rounded-[7px] border-2 transition-all ${
                    idx === slideIdx
                      ? "border-ink shadow-jk-sm"
                      : "border-transparent opacity-60 hover:opacity-95"
                  }`}
                >
                  <img
                    src={slide.image_url}
                    alt={`Slide ${idx + 1}`}
                    loading="lazy"
                    className="h-full w-full object-cover"
                  />
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Right: Editorial Details */}
        <div className="flex flex-col justify-between p-6 lg:col-span-6">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-1.5">
                <span
                  className="rounded-jk-sm px-2.5 py-0.5 text-[11px] font-bold text-[#141210]"
                  style={{ backgroundColor: topicMeta?.pastelBg ?? "#f6dc84" }}
                >
                  {topicMeta?.label ?? post.topic}
                </span>
                <span className="rounded-jk-sm border border-edge bg-paper-2 px-2 py-0.5 text-[11px] font-semibold text-ink-2">
                  {depthLabel}
                </span>
                {post.feed_bucket === "cross_skill" && (
                  <span className="inline-flex items-center gap-1 rounded-jk-sm bg-jk-cyan px-2 py-0.5 text-[11px] font-bold text-[#141210]">
                    <Compass className="h-3 w-3" />
                    Cross-Skill
                  </span>
                )}
                {post.feed_bucket === "trending" && (
                  <span className="inline-flex items-center gap-1 rounded-jk-sm bg-jk-orange px-2 py-0.5 text-[11px] font-bold text-[#141210]">
                    <Flame className="h-3 w-3" />
                    Trending
                  </span>
                )}
              </div>

              <time className="text-xs font-medium text-ink-4" dateTime={post.published_at}>
                {formatRelativeTime(post.published_at)}
              </time>
            </div>

            <h2 className="mt-4 text-[21px] font-extrabold leading-snug tracking-[-0.02em] text-ink">
              {post.title}
            </h2>

            <p className="mt-3 text-[14px] leading-relaxed text-ink-2">{post.caption}</p>

            {post.tags.length > 0 && (
              <div className="mt-4 flex flex-wrap gap-1.5">
                {post.tags.map((tag) => (
                  <span
                    key={tag}
                    className="rounded-jk-sm border border-edge bg-paper-2 px-2 py-0.5 font-mono text-[11px] font-medium text-ink-3"
                  >
                    #{tag}
                  </span>
                ))}
              </div>
            )}

            <a
              href={post.source_url}
              target="_blank"
              rel="noopener noreferrer"
              onClick={() => onClickSource(post)}
              className="mt-5 flex items-center justify-between gap-3 rounded-jk border border-edge bg-paper-2/70 p-3.5 transition hover:border-edge-strong hover:bg-surface-2"
            >
              <div className="min-w-0">
                <div className="text-[10px] font-bold uppercase tracking-wider text-ink-4">
                  Original Source
                </div>
                <div className="mt-0.5 truncate text-[12.5px] font-bold text-ink">
                  {post.source_title}
                </div>
              </div>
              <ExternalLink className="h-4 w-4 shrink-0 text-ink-2" />
            </a>
          </div>

          <div className="mt-6 space-y-3 border-t border-edge pt-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-semibold text-ink-3">Calibrate depth:</span>
              <div className="flex items-center gap-1 rounded-jk border border-edge bg-paper-2 p-1">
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
                      className={`rounded-jk-sm px-2.5 py-1 text-xs font-semibold transition ${
                        active
                          ? "bg-ink text-paper shadow-jk-sm"
                          : "text-ink-3 hover:bg-surface hover:text-ink"
                      }`}
                    >
                      {btn.label}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="flex items-center gap-2.5">
              <button
                type="button"
                onClick={() => onToggleSave(post)}
                className={`flex flex-1 items-center justify-center gap-2 rounded-jk border py-2.5 text-xs font-bold shadow-jk-sm transition ${
                  post.is_saved
                    ? "border-[#141210]/15 bg-jk-yellow text-[#141210]"
                    : "border-ink bg-ink text-paper hover:opacity-90"
                }`}
              >
                <Bookmark className={`h-4 w-4 ${post.is_saved ? "fill-current" : ""}`} />
                {post.is_saved ? "Saved in Library" : "Save to Library"}
              </button>

              {post.twin_post_id && onFlipPerspective && (
                <button
                  type="button"
                  onClick={() => onFlipPerspective(post.twin_post_id!)}
                  className="inline-flex items-center justify-center gap-1.5 rounded-jk border border-[#141210]/15 bg-jk-yellow px-3.5 py-2.5 text-xs font-extrabold text-[#141210] shadow-jk-sm transition hover:brightness-95"
                >
                  <ArrowLeftRight className="h-3.5 w-3.5" />
                  Flip to {post.track === "ic" ? "Leader" : "IC"}
                </button>
              )}

              <button
                type="button"
                onClick={() => onOpenReader(post, slideIdx)}
                className="inline-flex items-center justify-center gap-1.5 rounded-jk border border-edge bg-field px-4 py-2.5 text-xs font-bold text-ink shadow-jk-sm transition hover:border-edge-strong"
              >
                <Maximize2 className="h-3.5 w-3.5" />
                Toolkit
              </button>
            </div>
          </div>
        </div>
      </div>
    </article>
  );
}
