import { useState } from "react";
import { ArrowRight, Link2, Loader2, Sparkles } from "lucide-react";
import { TOPICS, type Post, type TopicId, type TrackType } from "@/types/pulse";

interface UrlToDeckBoxProps {
  activeTrack: TrackType;
  onGenerate: (url: string, topic: TopicId | "auto") => Promise<Post[]>;
}

const SAMPLE_URLS = [
  { label: "arXiv Paper", url: "https://arxiv.org/abs/1706.03762" },
  { label: "Kubernetes Docs", url: "https://kubernetes.io/docs/concepts/overview/" },
  { label: "Cloudflare Blog", url: "https://blog.cloudflare.com/" },
];

export function UrlToDeckBox({ activeTrack, onGenerate }: UrlToDeckBoxProps) {
  const [url, setUrl] = useState("");
  const [topic, setTopic] = useState<TopicId | "auto">("auto");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = url.trim();
    if (!trimmed) return;
    setBusy(true);
    setError(null);
    try {
      await onGenerate(trimmed, topic);
      setUrl("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not generate deck from that URL.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="rounded-jk-lg border border-edge-strong bg-jk-yellow/20 p-4 shadow-jk sm:p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-jk border border-edge bg-field text-ink shadow-jk-sm">
            <Link2 className="h-4 w-4" />
          </span>
          <div>
            <h2 className="text-[15px] font-extrabold tracking-[-0.015em] text-ink">
              Drop any URL &rarr; Instant Dual-Track Deck
            </h2>
            <p className="text-[12px] text-ink-3">
              Paste any arXiv paper, engineering blog, or cloud doc to render both{" "}
              <strong className="text-ink">IC</strong> &amp; <strong className="text-ink">Leader</strong>{" "}
              4:5 visual decks + Work Toolkit.
            </p>
          </div>
        </div>
        <span className="rounded-jk-sm border border-edge bg-field px-2 py-0.5 font-mono text-[10.5px] font-bold text-ink-2">
          Universal studio
        </span>
      </div>

      <form onSubmit={handleSubmit} className="mt-3.5 flex flex-col gap-2 sm:flex-row">
        <input
          type="url"
          required
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="https://arxiv.org/abs/... or any engineering blog URL"
          className="h-10 flex-1 rounded-jk border border-edge bg-field px-3.5 text-[13px] font-medium text-ink placeholder-ink-4 shadow-jk-sm outline-none transition focus:border-ink"
        />

        <select
          value={topic}
          onChange={(e) => setTopic(e.target.value as TopicId | "auto")}
          aria-label="Topic classification"
          className="h-10 rounded-jk border border-edge bg-field px-3 text-[12px] font-semibold text-ink-2 shadow-jk-sm outline-none focus:border-ink"
        >
          <option value="auto">Auto-detect topic</option>
          {TOPICS.map((t) => (
            <option key={t.id} value={t.id}>
              {t.shortLabel}
            </option>
          ))}
        </select>

        <button
          type="submit"
          disabled={busy || !url.trim()}
          className="inline-flex h-10 shrink-0 items-center justify-center gap-2 rounded-jk bg-ink px-4 text-[12.5px] font-bold text-paper shadow-jk-sm transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {busy ? (
            <>
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              Rendering 8 slides...
            </>
          ) : (
            <>
              <Sparkles className="h-3.5 w-3.5" />
              Generate Deck
              <ArrowRight className="h-3.5 w-3.5" />
            </>
          )}
        </button>
      </form>

      <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 text-[11px]">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="font-semibold text-ink-3">Try:</span>
          {SAMPLE_URLS.map((item) => (
            <button
              key={item.url}
              type="button"
              onClick={() => setUrl(item.url)}
              className="rounded-jk-sm border border-edge bg-field px-2 py-0.5 font-medium text-ink-2 transition hover:border-edge-strong hover:text-ink"
            >
              {item.label}
            </button>
          ))}
        </div>
        <span className="inline-flex items-center gap-1.5 text-ink-3">
          <span className="h-2 w-2 rounded-full bg-emerald-500" />
          Opens directly in {activeTrack === "leader" ? "Leader" : "IC"} Reader
        </span>
      </div>

      {error && (
        <p className="mt-2.5 rounded-jk-sm border border-red-500/30 bg-red-500/10 px-3 py-1.5 text-xs font-medium text-red-700">
          {error}
        </p>
      )}
    </div>
  );
}
