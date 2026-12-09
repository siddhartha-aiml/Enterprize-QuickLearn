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

interface FeedGridCardProps {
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

export function FeedGridCard({
  post,
  registerElement,
  onOpenReader,
  onFlipPerspective,
  onToggleSave,
  onClickSource,
  onSwipeComplete,
  onDepthFeedback,
}: FeedGridCardProps) {
  const cardRef = useRef<HTMLElement | null>(null);
  const [slideIdx, setSlideIdx] = useState(0);
  const completedRef = useRef(false);
  const totalSlides = post.slides.length;

  useEffect(() => {
    if (!registerElement) return;
    registerElement(post.id, cardRef.current);
    return () => registerElement(post.id, null);
  }, [post.id, registerElement]);

  const stepSlide = (delta: number, e: React.MouseEvent) => {
    e.stopPropagation();
    const next = Math.max(0, Math.min(totalSlides - 1, slideIdx + delta));
    setSlideIdx(next);
    if (next >= totalSlides - 1 && totalSlides > 1 && !completedRef.current) {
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
      className="group flex flex-col overflow-hidden rounded-jk-lg border border-edge bg-surface shadow-jk transition-all duration-200 hover:-translate-y-[2px] hover:border-edge-strong hover:shadow-jk-lg"
    >
      {/* Inset Clean 4:5 Slide Frame */}
      <div className="p-2.5 pb-0">
        <div
          onClick={() => onOpenReader(post, slideIdx)}
          className="relative aspect-[4/5] w-full cursor-pointer overflow-hidden rounded-jk border border-edge bg-surface-2"
        >
          {currentSlide && (
            <img
              src={currentSlide.image_url}
              alt={currentSlide.alt_text}
              loading="lazy"
              className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.012]"
            />
          )}

          {slideIdx > 0 && (
            <button
              type="button"
              aria-label="Previous slide"
              onClick={(e) => stepSlide(-1, e)}
              className="absolute left-2 top-1/2 flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-full border border-edge bg-field/95 text-ink opacity-0 shadow-jk transition hover:bg-field group-hover:opacity-100"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
          )}
          {slideIdx < totalSlides - 1 && (
            <button
              type="button"
              aria-label="Next slide"
              onClick={(e) => stepSlide(1, e)}
              className="absolute right-2 top-1/2 flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-full border border-edge bg-field/95 text-ink opacity-0 shadow-jk transition hover:bg-field group-hover:opacity-100"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          )}

          <div className="pointer-events-none absolute inset-x-2.5 bottom-2.5 flex justify-end">
            <span className="inline-flex items-center gap-1 rounded-jk-sm border border-[#141210]/15 bg-jk-yellow px-2 py-0.5 text-[10.5px] font-bold text-[#141210] opacity-0 shadow-jk-sm transition group-hover:opacity-100">
              <Maximize2 className="h-2.5 w-2.5" />
              Read deck {slideIdx + 1}/{totalSlides}
            </span>
          </div>
        </div>

        {/* Clickable Segmented Progress Strip */}
        <div className="mt-2.5 flex gap-1 px-0.5">
          {post.slides.map((s, idx) => (
            <button
              key={s.id}
              type="button"
              aria-label={`Slide ${idx + 1}`}
              onClick={() => setSlideIdx(idx)}
              className={`h-[4px] flex-1 rounded-full transition-all ${
                idx <= slideIdx ? "bg-ink" : "bg-surface-2 hover:bg-edge-strong"
              }`}
            />
          ))}
        </div>
      </div>

      {/* Metadata & Controls */}
      <div className="flex flex-1 flex-col justify-between p-3.5 pt-3">
        <div>
          <div className="flex items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-1.5">
              <span
                className="rounded-[5px] px-2 py-0.5 text-[10.5px] font-bold text-[#141210]"
                style={{ backgroundColor: topicMeta?.pastelBg ?? "#f6dc84" }}
              >
                {topicMeta?.shortLabel ?? post.topic}
              </span>
              <span className="rounded-[5px] border border-edge bg-paper-2 px-1.5 py-0.5 text-[10.5px] font-semibold text-ink-2">
                {depthLabel}
              </span>
              {post.feed_bucket === "trending" && (
                <span className="inline-flex items-center gap-0.5 rounded-[5px] bg-jk-orange px-1.5 py-0.5 text-[10px] font-bold text-[#141210]">
                  <Flame className="h-2.5 w-2.5" />
                  Hot
                </span>
              )}
              {post.feed_bucket === "cross_skill" && (
                <span className="inline-flex items-center gap-0.5 rounded-[5px] bg-jk-cyan px-1.5 py-0.5 text-[10px] font-bold text-[#141210]">
                  <Compass className="h-2.5 w-2.5" />
                  Explore
                </span>
              )}
            </div>

            <div className="flex items-center gap-1.5">
              <time className="text-[11px] font-medium text-ink-4" dateTime={post.published_at}>
                {formatRelativeTime(post.published_at)}
              </time>
              <button
                type="button"
                aria-label={post.is_saved ? "Remove bookmark" : "Save bookmark"}
                onClick={(e) => {
                  e.stopPropagation();
                  onToggleSave(post);
                }}
                className={`flex h-7 w-7 items-center justify-center rounded-jk-sm border transition ${
                  post.is_saved
                    ? "border-[#141210]/15 bg-jk-yellow text-[#141210] shadow-jk-sm"
                    : "border-edge bg-field text-ink-3 hover:border-edge-strong hover:text-ink"
                }`}
              >
                <Bookmark className={`h-3.5 w-3.5 ${post.is_saved ? "fill-current" : ""}`} />
              </button>
            </div>
          </div>

          <h3
            onClick={() => onOpenReader(post, slideIdx)}
            className="mt-2.5 line-clamp-2 cursor-pointer text-[14.5px] font-extrabold leading-snug tracking-[-0.01em] text-ink transition hover:text-accent"
          >
            {post.title}
          </h3>
          <p className="mt-1.5 line-clamp-2 text-[12.5px] leading-relaxed text-ink-3">
            {post.caption}
          </p>
        </div>

        {/* Footer: Compact Depth Calibrator + Source Link */}
        <div className="mt-3.5 flex items-center justify-between gap-2 border-t border-edge pt-3">
          <div className="flex items-center gap-0.5 rounded-jk-sm border border-edge bg-paper-2 p-0.5">
            {(
              [
                { id: "depth_too_basic", label: "Basic" },
                { id: "depth_just_right", label: "Right" },
                { id: "depth_too_deep", label: "Deep" },
              ] as const
            ).map((btn) => {
              const active = post.user_depth_feedback === btn.id;
              return (
                <button
                  key={btn.id}
                  type="button"
                  onClick={() => onDepthFeedback(post, btn.id)}
                  className={`rounded-[4px] px-2 py-0.5 text-[10.5px] font-semibold transition ${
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

          <div className="flex items-center gap-1">
            {post.twin_post_id && onFlipPerspective && (
              <button
                type="button"
                title={`Flip to ${post.track === "ic" ? "Leader" : "IC"} perspective`}
                onClick={(e) => {
                  e.stopPropagation();
                  onFlipPerspective(post.twin_post_id!);
                }}
                className="inline-flex items-center gap-1 rounded-jk-sm border border-edge bg-field px-2 py-1 text-[11px] font-bold text-ink-2 transition hover:border-edge-strong hover:text-ink"
              >
                <ArrowLeftRight className="h-3 w-3" />
                {post.track === "ic" ? "Leader" : "IC"}
              </button>
            )}
            <a
              href={post.source_url}
              target="_blank"
              rel="noopener noreferrer"
              onClick={() => onClickSource(post)}
              className="inline-flex items-center gap-1 rounded-jk-sm px-2 py-1 text-[11.5px] font-semibold text-ink-2 transition hover:bg-surface-2 hover:text-ink"
            >
              Source
              <ExternalLink className="h-3 w-3" />
            </a>
          </div>
        </div>
      </div>
    </article>
  );
}
