"use client";

import { useEffect, useRef, useState } from "react";
import {
  Bookmark,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  Flame,
  Compass,
} from "lucide-react";
import {
  DEPTH_LABELS,
  TOPIC_MAP,
  formatRelativeTime,
  type EventType,
  type Post,
} from "@/types/pulse";

interface CarouselPostCardProps {
  post: Post;
  registerElement?: (postId: string, el: HTMLElement | null) => void;
  onToggleSave: (post: Post) => void;
  onClickSource: (post: Post) => void;
  onSwipeComplete: (post: Post) => void;
  onDepthFeedback: (
    post: Post,
    feedback: Extract<EventType, "depth_too_basic" | "depth_just_right" | "depth_too_deep">
  ) => void;
}

export function CarouselPostCard({
  post,
  registerElement,
  onToggleSave,
  onClickSource,
  onSwipeComplete,
  onDepthFeedback,
}: CarouselPostCardProps) {
  const cardRef = useRef<HTMLElement | null>(null);
  const scrollerRef = useRef<HTMLDivElement | null>(null);
  const [activeSlide, setActiveSlide] = useState(0);
  const [captionExpanded, setCaptionExpanded] = useState(false);
  const completedSentRef = useRef(false);

  const totalSlides = post.slides.length;

  useEffect(() => {
    if (!registerElement) return;
    registerElement(post.id, cardRef.current);
    return () => registerElement(post.id, null);
  }, [post.id, registerElement]);

  const handleScroll = () => {
    const el = scrollerRef.current;
    if (!el || el.clientWidth === 0) return;
    const idx = Math.round(el.scrollLeft / el.clientWidth);
    if (idx !== activeSlide) {
      setActiveSlide(idx);
    }
    if (idx >= totalSlides - 1 && totalSlides > 1 && !completedSentRef.current) {
      completedSentRef.current = true;
      onSwipeComplete(post);
    }
  };

  const scrollToSlide = (targetIdx: number) => {
    const el = scrollerRef.current;
    if (!el) return;
    const clamped = Math.max(0, Math.min(totalSlides - 1, targetIdx));
    el.scrollTo({ left: clamped * el.clientWidth, behavior: "smooth" });
    setActiveSlide(clamped);
    if (clamped >= totalSlides - 1 && totalSlides > 1 && !completedSentRef.current) {
      completedSentRef.current = true;
      onSwipeComplete(post);
    }
  };

  const topicLabel = TOPIC_MAP[post.topic]?.shortLabel ?? post.topic;
  const depthLabel = DEPTH_LABELS[post.depth_level] ?? "Practitioner";
  const depthStyle =
    post.depth_level === 1
      ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
      : post.depth_level === 2
      ? "border-sky-500/30 bg-sky-500/10 text-sky-300"
      : "border-violet-500/30 bg-violet-500/10 text-violet-300";

  return (
    <article
      ref={cardRef}
      data-post-id={post.id}
      className="border-b border-slate-800/80 bg-[#0b101d] pb-5 pt-3.5 sm:rounded-2xl sm:border sm:border-slate-800/90 sm:shadow-xl sm:shadow-black/30"
    >
      {/* Header */}
      <div className="flex items-center justify-between px-3.5 pb-2.5">
        <div className="flex flex-wrap items-center gap-1.5">
          <span
            className={`rounded-md px-2 py-0.5 text-[11px] font-bold tracking-wide ${
              post.track === "ic"
                ? "bg-sky-500/15 text-sky-300"
                : "bg-amber-500/15 text-amber-300"
            }`}
          >
            {topicLabel}
          </span>
          <span className={`rounded-md border px-2 py-0.5 text-[11px] font-semibold ${depthStyle}`}>
            {depthLabel}
          </span>
          {post.feed_bucket === "cross_skill" && (
            <span className="inline-flex items-center gap-1 rounded-md bg-teal-500/10 px-1.5 py-0.5 text-[10px] font-semibold text-teal-300">
              <Compass className="h-3 w-3" />
              Cross-Skill
            </span>
          )}
          {post.feed_bucket === "trending" && (
            <span className="inline-flex items-center gap-1 rounded-md bg-orange-500/15 px-1.5 py-0.5 text-[10px] font-semibold text-orange-300">
              <Flame className="h-3 w-3" />
              Trending
            </span>
          )}
        </div>
        <time className="text-[11px] text-slate-400" dateTime={post.published_at}>
          {formatRelativeTime(post.published_at)}
        </time>
      </div>

      {/* Media: 4:5 Swipeable Carousel */}
      <div className="group relative w-full overflow-hidden bg-slate-950">
        {/* Slide counter pill */}
        {totalSlides > 1 && (
          <div className="pointer-events-none absolute right-3 top-3 z-10 rounded-full bg-slate-950/75 px-2.5 py-1 font-mono text-[11px] font-semibold text-slate-100 backdrop-blur-sm">
            {activeSlide + 1}/{totalSlides}
          </div>
        )}

        {/* Horizontal scroll-snap container */}
        <div
          ref={scrollerRef}
          onScroll={handleScroll}
          className="no-scrollbar flex w-full snap-x snap-mandatory overflow-x-auto scroll-smooth"
        >
          {post.slides.map((slide) => (
            <div
              key={slide.id}
              className="aspect-[4/5] w-full shrink-0 snap-center bg-slate-950"
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={slide.image_url}
                alt={slide.alt_text}
                loading={slide.slide_number === 1 ? "eager" : "lazy"}
                draggable={false}
                className="h-full w-full select-none object-cover"
              />
            </div>
          ))}
        </div>

        {/* Desktop / tap arrow buttons */}
        {activeSlide > 0 && (
          <button
            type="button"
            aria-label="Previous slide"
            onClick={() => scrollToSlide(activeSlide - 1)}
            className="absolute left-2.5 top-1/2 z-10 flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-full bg-slate-950/70 text-white opacity-85 shadow-md backdrop-blur-sm transition hover:bg-slate-900 sm:opacity-0 sm:group-hover:opacity-100"
          >
            <ChevronLeft className="h-5 w-5" />
          </button>
        )}
        {activeSlide < totalSlides - 1 && (
          <button
            type="button"
            aria-label="Next slide"
            onClick={() => scrollToSlide(activeSlide + 1)}
            className="absolute right-2.5 top-1/2 z-10 flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-full bg-slate-950/70 text-white opacity-85 shadow-md backdrop-blur-sm transition hover:bg-slate-900 sm:opacity-0 sm:group-hover:opacity-100"
          >
            <ChevronRight className="h-5 w-5" />
          </button>
        )}
      </div>

      {/* Slide indicator dots */}
      {totalSlides > 1 && (
        <div className="flex items-center justify-center gap-1.5 pt-2.5">
          {post.slides.map((slide, idx) => (
            <button
              key={slide.id}
              type="button"
              aria-label={`Go to slide ${idx + 1}`}
              onClick={() => scrollToSlide(idx)}
              className={`h-1.5 rounded-full transition-all ${
                idx === activeSlide
                  ? post.track === "ic"
                    ? "w-5 bg-sky-400"
                    : "w-5 bg-amber-400"
                  : "w-1.5 bg-slate-700 hover:bg-slate-500"
              }`}
            />
          ))}
        </div>
      )}

      {/* Action Bar: Save + Source + Compact Depth Calibrator */}
      <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 px-3.5">
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => onToggleSave(post)}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition-all ${
              post.is_saved
                ? "border-sky-400/50 bg-sky-500/15 text-sky-300"
                : "border-slate-800 bg-slate-900/70 text-slate-300 hover:border-slate-700 hover:text-white"
            }`}
          >
            <Bookmark className={`h-3.5 w-3.5 ${post.is_saved ? "fill-current" : ""}`} />
            {post.is_saved ? "Saved" : "Save"}
          </button>

          <a
            href={post.source_url}
            target="_blank"
            rel="noopener noreferrer"
            onClick={() => onClickSource(post)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900/70 px-2.5 py-1.5 text-xs font-semibold text-slate-300 transition hover:border-slate-700 hover:text-white"
          >
            <ExternalLink className="h-3.5 w-3.5" />
            Source
          </a>
        </div>

        {/* Depth Calibrator */}
        <div
          className="flex items-center gap-1 rounded-lg border border-slate-800/90 bg-slate-900/60 p-0.5"
          aria-label="Depth calibrator"
        >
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
                className={`rounded-md px-2 py-1 text-[11px] font-medium transition-all ${
                  active
                    ? "bg-indigo-500/25 text-indigo-200 ring-1 ring-indigo-400/40"
                    : "text-slate-400 hover:bg-slate-800 hover:text-slate-200"
                }`}
              >
                {btn.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Footer: Title, Expandable Caption, Tags */}
      <div className="mt-3 px-3.5">
        <h3 className="text-[15px] font-bold leading-snug text-slate-100">{post.title}</h3>

        <p
          className={`mt-1.5 text-[13px] leading-relaxed text-slate-300 ${
            captionExpanded ? "" : "line-clamp-2"
          }`}
        >
          {post.caption}
        </p>
        {post.caption.length > 110 && (
          <button
            type="button"
            onClick={() => setCaptionExpanded((v) => !v)}
            className="mt-0.5 text-xs font-semibold text-slate-400 hover:text-sky-400"
          >
            {captionExpanded ? "Show less" : "more"}
          </button>
        )}

        {post.tags.length > 0 && (
          <div className="mt-2.5 flex flex-wrap gap-1.5">
            {post.tags.map((tag) => (
              <span
                key={tag}
                className="rounded-md bg-slate-900 px-2 py-0.5 font-mono text-[11px] text-slate-400"
              >
                #{tag}
              </span>
            ))}
          </div>
        )}
      </div>
    </article>
  );
}
