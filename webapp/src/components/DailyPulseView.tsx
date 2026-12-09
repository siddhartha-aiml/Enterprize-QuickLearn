import { CheckCircle2, Clock, Flame, Play, Sparkles } from "lucide-react";
import { FeedGridCard } from "@/components/FeedGridCard";
import type { DailyPulseResponse, EventType, Post } from "@/types/pulse";

interface DailyPulseViewProps {
  daily: DailyPulseResponse;
  onOpenReader: (post: Post, startSlide?: number) => void;
  onFlipPerspective: (twinId: string) => void;
  onToggleSave: (post: Post) => void;
  onClickSource: (post: Post) => void;
  onSwipeComplete: (post: Post) => void;
  onDepthFeedback: (
    post: Post,
    feedback: Extract<EventType, "depth_too_basic" | "depth_just_right" | "depth_too_deep">
  ) => void;
}

export function DailyPulseView({
  daily,
  onOpenReader,
  onFlipPerspective,
  onToggleSave,
  onClickSource,
  onSwipeComplete,
  onDepthFeedback,
}: DailyPulseViewProps) {
  const completedSet = new Set(daily.completed_ids);
  const pct =
    daily.total_count > 0
      ? Math.round((daily.completed_count / daily.total_count) * 100)
      : 0;
  const nextUnread = daily.items.find((item) => !completedSet.has(item.id)) ?? daily.items[0];

  return (
    <div className="space-y-6">
      <div className="rounded-jk-lg border border-edge bg-surface p-6 shadow-jk">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[#141210]/15 bg-jk-yellow px-3 py-0.5 text-[11px] font-extrabold text-[#141210]">
                <Sparkles className="h-3 w-3" />
                Daily 5 Ritual &middot; {daily.date}
              </span>
              <span className="inline-flex items-center gap-1 rounded-full border border-edge bg-paper-2 px-2.5 py-0.5 text-[11px] font-bold text-ink-2">
                <Clock className="h-3 w-3" />
                ~5 min read
              </span>
              <span className="inline-flex items-center gap-1 rounded-full border border-[#141210]/15 bg-jk-orange px-2.5 py-0.5 text-[11px] font-bold text-[#141210]">
                <Flame className="h-3 w-3" />
                {daily.streak_days} day streak
              </span>
            </div>

            <h2 className="mt-3 text-[26px] font-black tracking-[-0.025em] text-ink">
              Today&apos;s 5-Minute Pulse
            </h2>
            <p className="mt-1 text-[13.5px] text-ink-3">
              A finite daily sequence: 3 Core Track briefs + 1 Cross-Skill stretch + 1 Trending
              pick. Finish all slides or pass the 30s Pulse Check to complete each card.
            </p>
          </div>

          {nextUnread && (
            <button
              type="button"
              onClick={() => onOpenReader(nextUnread, 0)}
              className="inline-flex shrink-0 items-center gap-2 rounded-jk bg-ink px-5 py-3 text-[13px] font-bold text-paper shadow-jk-sm transition hover:opacity-90"
            >
              <Play className="h-4 w-4 fill-current" />
              {daily.completed_count === 0
                ? "Start Daily 5"
                : daily.completed_count >= daily.total_count
                ? "Review Today's Decks"
                : `Continue (${daily.completed_count}/${daily.total_count})`}
            </button>
          )}
        </div>

        <div className="mt-5">
          <div className="mb-1.5 flex items-center justify-between text-[12px] font-bold">
            <span className="text-ink-2">
              {daily.completed_count} of {daily.total_count} decks completed today
            </span>
            <span className="font-mono text-ink">{pct}%</span>
          </div>
          <div className="h-2.5 w-full overflow-hidden rounded-full border border-edge bg-paper-2">
            <div
              className="h-full rounded-full bg-jk-mint transition-all duration-500"
              style={{ width: `${pct}%` }}
            />
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
        {daily.items.map((post, idx) => {
          const isDone = completedSet.has(post.id);
          return (
            <div key={post.id} className="relative">
              <div className="mb-2 flex items-center justify-between px-1 text-[11.5px] font-bold">
                <span className="text-ink-3">Brief #{idx + 1}</span>
                {isDone ? (
                  <span className="inline-flex items-center gap-1 rounded-full bg-jk-mint px-2 py-0.5 text-[10.5px] font-extrabold text-[#141210]">
                    <CheckCircle2 className="h-3 w-3" />
                    Completed
                  </span>
                ) : (
                  <span className="text-ink-4">Pending</span>
                )}
              </div>
              <FeedGridCard
                post={post}
                onOpenReader={onOpenReader}
                onFlipPerspective={onFlipPerspective}
                onToggleSave={onToggleSave}
                onClickSource={onClickSource}
                onSwipeComplete={onSwipeComplete}
                onDepthFeedback={onDepthFeedback}
              />
            </div>
          );
        })}
      </div>
    </div>
  );
}
