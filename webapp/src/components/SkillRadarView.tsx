import { Award, Bookmark, CheckCircle2, Flame, SlidersHorizontal, Target } from "lucide-react";
import {
  DEPTH_LABELS,
  TOPIC_MAP,
  type SkillRadarResponse,
  type TopicId,
} from "@/types/pulse";

interface SkillRadarViewProps {
  radar: SkillRadarResponse;
  onSelectTopic: (topic: TopicId) => void;
  onOpenPreferences: () => void;
}

export function SkillRadarView({
  radar,
  onSelectTopic,
  onOpenPreferences,
}: SkillRadarViewProps) {
  const topics = radar.topics;
  const cx = 190;
  const cy = 190;
  const maxR = 132;
  const count = topics.length || 7;

  const pointFor = (idx: number, ratio: number) => {
    const angle = (Math.PI * 2 * idx) / count - Math.PI / 2;
    return {
      x: cx + Math.cos(angle) * maxR * ratio,
      y: cy + Math.sin(angle) * maxR * ratio,
    };
  };

  const polygonPoints = topics
    .map((t, i) => {
      const pt = pointFor(i, Math.max(0.15, t.score / 100));
      return `${pt.x.toFixed(1)},${pt.y.toFixed(1)}`;
    })
    .join(" ");

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-3.5 sm:grid-cols-4">
        <div className="rounded-jk-lg border border-edge bg-surface p-4 shadow-jk">
          <div className="flex items-center justify-between text-[11px] font-bold uppercase tracking-wider text-ink-4">
            Streak
            <Flame className="h-4 w-4 text-amber-500" />
          </div>
          <div className="mt-2 font-mono text-2xl font-black text-ink">
            {radar.streak_days}d
          </div>
          <p className="mt-0.5 text-[11px] text-ink-3">Active learning days</p>
        </div>

        <div className="rounded-jk-lg border border-edge bg-surface p-4 shadow-jk">
          <div className="flex items-center justify-between text-[11px] font-bold uppercase tracking-wider text-ink-4">
            Completed
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
          </div>
          <div className="mt-2 font-mono text-2xl font-black text-ink">
            {radar.total_decks_completed}
          </div>
          <p className="mt-0.5 text-[11px] text-ink-3">Decks finished</p>
        </div>

        <div className="rounded-jk-lg border border-edge bg-surface p-4 shadow-jk">
          <div className="flex items-center justify-between text-[11px] font-bold uppercase tracking-wider text-ink-4">
            Saved
            <Bookmark className="h-4 w-4 text-indigo-500" />
          </div>
          <div className="mt-2 font-mono text-2xl font-black text-ink">
            {radar.total_saved}
          </div>
          <p className="mt-0.5 text-[11px] text-ink-3">Reference decks</p>
        </div>

        <div className="rounded-jk-lg border border-edge bg-surface p-4 shadow-jk">
          <div className="flex items-center justify-between text-[11px] font-bold uppercase tracking-wider text-ink-4">
            Pulse Checks
            <Target className="h-4 w-4 text-sky-500" />
          </div>
          <div className="mt-2 font-mono text-2xl font-black text-ink">
            {radar.quiz_accuracy !== null ? `${radar.quiz_accuracy}%` : "—"}
          </div>
          <p className="mt-0.5 text-[11px] text-ink-3">Scenario accuracy</p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="flex flex-col items-center justify-center rounded-jk-lg border border-edge bg-surface p-6 shadow-jk lg:col-span-5">
          <div className="mb-2 flex w-full items-center justify-between">
            <div>
              <h2 className="text-[16px] font-extrabold text-ink">T-Shaped Skill Radar</h2>
              <p className="text-[12px] text-ink-3">Live depth &amp; mastery across all 7 domains</p>
            </div>
            <Award className="h-5 w-5 text-ink-3" />
          </div>

          <svg viewBox="-32 0 444 380" className="w-full max-w-[390px]">
            {[0.25, 0.5, 0.75, 1.0].map((r) => (
              <polygon
                key={r}
                points={topics
                  .map((_, i) => {
                    const p = pointFor(i, r);
                    return `${p.x.toFixed(1)},${p.y.toFixed(1)}`;
                  })
                  .join(" ")}
                fill="none"
                stroke="var(--edge)"
                strokeWidth="1"
              />
            ))}

            {topics.map((_, i) => {
              const end = pointFor(i, 1.0);
              return (
                <line
                  key={i}
                  x1={cx}
                  y1={cy}
                  x2={end.x}
                  y2={end.y}
                  stroke="var(--edge)"
                  strokeWidth="1"
                />
              );
            })}

            <polygon
              points={polygonPoints}
              fill="rgba(246, 220, 132, 0.48)"
              stroke="var(--ink)"
              strokeWidth="2.2"
              strokeLinejoin="round"
            />

            {topics.map((t, i) => {
              const dot = pointFor(i, Math.max(0.15, t.score / 100));
              const lbl = pointFor(i, 1.2);
              const meta = TOPIC_MAP[t.topic];
              return (
                <g key={t.topic}>
                  <circle
                    cx={dot.x}
                    cy={dot.y}
                    r="5"
                    fill={meta?.pastelBg ?? "#f6dc84"}
                    stroke="var(--ink)"
                    strokeWidth="1.6"
                  />
                  <text
                    x={lbl.x}
                    y={lbl.y}
                    textAnchor="middle"
                    dominantBaseline="middle"
                    fill="var(--ink-2)"
                    fontSize="10.5"
                    fontWeight="700"
                  >
                    {meta?.shortLabel ?? t.label}
                  </text>
                </g>
              );
            })}
          </svg>

          <button
            type="button"
            onClick={onOpenPreferences}
            className="mt-2 inline-flex items-center gap-1.5 rounded-jk border border-edge bg-field px-3.5 py-2 text-xs font-bold text-ink shadow-jk-sm hover:border-edge-strong"
          >
            <SlidersHorizontal className="h-3.5 w-3.5" />
            Adjust Focus Topics &amp; Base Depth
          </button>
        </div>

        <div className="rounded-jk-lg border border-edge bg-surface p-6 shadow-jk lg:col-span-7">
          <h3 className="text-[16px] font-extrabold text-ink">Domain Mastery &amp; Calibration</h3>
          <p className="mt-0.5 text-[12px] text-ink-3">
            Click any domain to jump straight into its visual decks. Passing 30s Pulse Checks automatically elevates your depth level.
          </p>

          <div className="mt-4 space-y-3">
            {topics.map((t) => {
              const meta = TOPIC_MAP[t.topic];
              return (
                <button
                  key={t.topic}
                  type="button"
                  onClick={() => onSelectTopic(t.topic)}
                  className="block w-full rounded-jk border border-edge bg-paper-2/50 p-3.5 text-left transition hover:border-edge-strong hover:bg-paper-2"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span
                        className="h-3 w-3 rounded-[3px] border border-[#141210]/15"
                        style={{ backgroundColor: meta?.pastelBg ?? "#f6dc84" }}
                      />
                      <span className="text-[13.5px] font-bold text-ink">{t.label}</span>
                      {t.is_focus && (
                        <span className="rounded bg-ink px-1.5 py-0.5 text-[9.5px] font-bold uppercase text-paper">
                          Core
                        </span>
                      )}
                    </div>

                    <div className="flex items-center gap-2 text-[11.5px]">
                      <span className="rounded-jk-sm border border-edge bg-field px-2 py-0.5 font-mono font-bold text-ink-2">
                        L{t.depth_level} &middot; {DEPTH_LABELS[t.depth_level]}
                      </span>
                      <span className="font-mono font-extrabold text-ink">{t.score}%</span>
                    </div>
                  </div>

                  <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-surface-2">
                    <div
                      className="h-full rounded-full transition-all duration-500"
                      style={{
                        width: `${t.score}%`,
                        backgroundColor: meta?.pastelBg ?? "#f6dc84",
                      }}
                    />
                  </div>

                  <div className="mt-2 flex flex-wrap items-center gap-3 text-[11px] text-ink-3">
                    <span>{t.decks_completed} completed</span>
                    <span>&middot;</span>
                    <span>{t.saves} saved</span>
                    <span>&middot;</span>
                    <span>
                      {t.quiz_total > 0
                        ? `${t.quiz_correct}/${t.quiz_total} Pulse Checks passed`
                        : "No Pulse Checks yet"}
                    </span>
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
