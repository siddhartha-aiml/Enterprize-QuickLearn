import { useEffect, useMemo, useRef, useState } from "react";
import { ArrowRight, Briefcase, Code2, Search, X } from "lucide-react";
import { DEPTH_LABELS, TOPIC_MAP, type Post, type TrackType } from "@/types/pulse";

interface CommandPaletteProps {
  open: boolean;
  posts: Post[];
  activeTrack: TrackType;
  onClose: () => void;
  onSelectPost: (post: Post) => void;
  onSwitchTrack: (track: TrackType) => void;
}

export function CommandPalette({
  open,
  posts,
  activeTrack,
  onClose,
  onSelectPost,
  onSwitchTrack,
}: CommandPaletteProps) {
  const [query, setQuery] = useState("");
  const [activeIdx, setActiveIdx] = useState(0);
  const inputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (open) {
      setQuery("");
      setActiveIdx(0);
      window.setTimeout(() => inputRef.current?.focus(), 30);
    }
  }, [open]);

  const matches = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return posts.slice(0, 8);
    return posts
      .filter((p) =>
        `${p.title} ${p.caption} ${p.source_title} ${p.topic} ${p.tags.join(" ")}`
          .toLowerCase()
          .includes(q)
      )
      .slice(0, 10);
  }, [posts, query]);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
      } else if (e.key === "ArrowDown") {
        e.preventDefault();
        setActiveIdx((i) => Math.min(matches.length - 1, i + 1));
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        setActiveIdx((i) => Math.max(0, i - 1));
      } else if (e.key === "Enter" && matches[activeIdx]) {
        e.preventDefault();
        onSelectPost(matches[activeIdx]);
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, matches, activeIdx, onClose, onSelectPost]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-black/35 px-4 pt-[10vh] backdrop-blur-[3px]"
      onClick={onClose}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-[600px] overflow-hidden rounded-jk-lg border border-edge-strong bg-surface shadow-jk-xl"
      >
        {/* Search Input */}
        <div className="flex items-center gap-3 border-b border-edge px-4 py-3.5">
          <Search className="h-4 w-4 shrink-0 text-ink-3" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setActiveIdx(0);
            }}
            placeholder="Search briefs, papers, architecture patterns, tags..."
            className="w-full bg-transparent text-[14px] font-medium text-ink placeholder-ink-4 outline-none"
          />
          <button
            type="button"
            onClick={onClose}
            className="rounded-jk-sm p-1 text-ink-3 hover:bg-surface-2 hover:text-ink"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Quick Track Switch Strip */}
        <div className="flex items-center justify-between border-b border-edge bg-paper-2/70 px-4 py-2 text-[11.5px]">
          <span className="font-semibold text-ink-3">Quick switch track:</span>
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => {
                onSwitchTrack("ic");
                onClose();
              }}
              className={`inline-flex items-center gap-1 rounded-jk-sm px-2 py-1 font-bold transition ${
                activeTrack === "ic"
                  ? "bg-ink text-paper"
                  : "border border-edge bg-field text-ink-2 hover:text-ink"
              }`}
            >
              <Code2 className="h-3 w-3" />
              IC Technical
            </button>
            <button
              type="button"
              onClick={() => {
                onSwitchTrack("leader");
                onClose();
              }}
              className={`inline-flex items-center gap-1 rounded-jk-sm px-2 py-1 font-bold transition ${
                activeTrack === "leader"
                  ? "bg-ink text-paper"
                  : "border border-edge bg-field text-ink-2 hover:text-ink"
              }`}
            >
              <Briefcase className="h-3 w-3" />
              Leader Brief
            </button>
          </div>
        </div>

        {/* Results */}
        <div className="max-h-[380px] overflow-y-auto p-2">
          {matches.length === 0 ? (
            <div className="py-10 text-center text-xs text-ink-3">
              No matching briefs found for &ldquo;{query}&rdquo;.
            </div>
          ) : (
            matches.map((post, idx) => {
              const topic = TOPIC_MAP[post.topic];
              const selected = idx === activeIdx;
              return (
                <button
                  key={post.id}
                  type="button"
                  onMouseEnter={() => setActiveIdx(idx)}
                  onClick={() => {
                    onSelectPost(post);
                    onClose();
                  }}
                  className={`flex w-full items-center justify-between gap-3 rounded-jk px-3 py-2.5 text-left transition ${
                    selected ? "bg-surface-2" : "hover:bg-surface-2/60"
                  }`}
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <span
                      className="h-8 w-8 shrink-0 rounded-[7px] border border-[#141210]/10"
                      style={{ backgroundColor: topic?.pastelBg ?? "#f6dc84" }}
                    />
                    <div className="min-w-0">
                      <div className="truncate text-[13px] font-bold text-ink">{post.title}</div>
                      <div className="mt-0.5 flex items-center gap-2 text-[11px] text-ink-3">
                        <span>{topic?.shortLabel}</span>
                        <span>&middot;</span>
                        <span>{DEPTH_LABELS[post.depth_level]}</span>
                        <span>&middot;</span>
                        <span className="truncate">{post.source_title}</span>
                      </div>
                    </div>
                  </div>
                  <ArrowRight className="h-3.5 w-3.5 shrink-0 text-ink-3" />
                </button>
              );
            })
          )}
        </div>

        {/* Footer Hints */}
        <div className="flex items-center justify-between border-t border-edge bg-paper-2/60 px-4 py-2 text-[11px] text-ink-3">
          <span>{matches.length} visual decks</span>
          <div className="flex items-center gap-2">
            <span className="flex items-center gap-1">
              <kbd className="jk-kbd">&uarr;</kbd>
              <kbd className="jk-kbd">&darr;</kbd> navigate
            </span>
            <span className="flex items-center gap-1">
              <kbd className="jk-kbd">&crarr;</kbd> open
            </span>
            <span className="flex items-center gap-1">
              <kbd className="jk-kbd">Esc</kbd> close
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
