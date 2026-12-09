"use client";

import { Bookmark, SlidersHorizontal, Sparkles } from "lucide-react";
import type { TrackType } from "@/types/pulse";

interface TopBarProps {
  activeTrack: TrackType;
  onTrackChange: (track: TrackType) => void;
  showBookmarks: boolean;
  onToggleBookmarks: () => void;
  bookmarkCount: number;
  onOpenPreferences: () => void;
}

export function TopBar({
  activeTrack,
  onTrackChange,
  showBookmarks,
  onToggleBookmarks,
  bookmarkCount,
  onOpenPreferences,
}: TopBarProps) {
  return (
    <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-[#090e1a]/90 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-[480px] items-center justify-between px-3 sm:px-4">
        {/* Brand */}
        <button
          type="button"
          onClick={() => {
            if (showBookmarks) onToggleBookmarks();
            window.scrollTo({ top: 0, behavior: "smooth" });
          }}
          className="flex items-center gap-2 text-left focus:outline-none"
        >
          <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-gradient-to-br from-sky-400 to-indigo-500 text-slate-950 shadow-sm shadow-sky-500/30">
            <Sparkles className="h-4 w-4 stroke-[2.5]" />
          </span>
          <span className="text-[15px] font-bold tracking-tight text-slate-100">
            Quarks <span className="text-sky-400">Pulse</span>
          </span>
        </button>

        {/* Instant Track Toggle (IC / Leader) */}
        <div
          role="tablist"
          aria-label="Perspective track"
          className="flex items-center rounded-full border border-slate-700/80 bg-slate-900/90 p-0.5"
        >
          <button
            type="button"
            role="tab"
            aria-selected={activeTrack === "ic"}
            onClick={() => onTrackChange("ic")}
            className={`rounded-full px-3 py-1 text-xs font-semibold transition-all ${
              activeTrack === "ic"
                ? "bg-sky-500 text-slate-950 shadow-sm"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            IC
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTrack === "leader"}
            onClick={() => onTrackChange("leader")}
            className={`rounded-full px-3 py-1 text-xs font-semibold transition-all ${
              activeTrack === "leader"
                ? "bg-amber-400 text-slate-950 shadow-sm"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            Leader
          </button>
        </div>

        {/* Right Actions: Bookmarks + Preferences */}
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={onToggleBookmarks}
            aria-label="Saved bookmarks"
            title="Saved bookmarks"
            className={`relative flex h-9 w-9 items-center justify-center rounded-lg transition-colors ${
              showBookmarks
                ? "bg-sky-500/20 text-sky-300"
                : "text-slate-400 hover:bg-slate-800/80 hover:text-slate-100"
            }`}
          >
            <Bookmark className={`h-[18px] w-[18px] ${showBookmarks ? "fill-current" : ""}`} />
            {bookmarkCount > 0 && (
              <span className="absolute right-1 top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-sky-500 px-1 text-[10px] font-bold text-slate-950">
                {bookmarkCount > 99 ? "99+" : bookmarkCount}
              </span>
            )}
          </button>

          <button
            type="button"
            onClick={onOpenPreferences}
            aria-label="Feed preferences"
            title="Feed preferences"
            className="flex h-9 w-9 items-center justify-center rounded-lg text-slate-400 transition-colors hover:bg-slate-800/80 hover:text-slate-100"
          >
            <SlidersHorizontal className="h-[18px] w-[18px]" />
          </button>
        </div>
      </div>
    </header>
  );
}
