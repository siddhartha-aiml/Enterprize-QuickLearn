import { useState } from "react";
import { ArrowLeft, ArrowRight, Briefcase, Check, Code2, Sparkles, X } from "lucide-react";
import { DEPTH_LEVELS, TOPICS, type TopicId, type TrackType } from "@/types/pulse";

interface OnboardingModalProps {
  initialTrack?: TrackType;
  initialTopics?: TopicId[];
  initialDepth?: 1 | 2 | 3;
  dismissible?: boolean;
  onClose?: () => void;
  onComplete: (selection: {
    track: TrackType;
    focus_topics: TopicId[];
    depth_level: 1 | 2 | 3;
  }) => Promise<void>;
}

export function OnboardingModal({
  initialTrack = "ic",
  initialTopics = ["ai_engineering", "data_engineering", "system_design"],
  initialDepth = 2,
  dismissible = false,
  onClose,
  onComplete,
}: OnboardingModalProps) {
  const [step, setStep] = useState<1 | 2 | 3>(1);
  const [track, setTrack] = useState<TrackType>(initialTrack);
  const [topics, setTopics] = useState<TopicId[]>(initialTopics);
  const [depth, setDepth] = useState<1 | 2 | 3>(initialDepth);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const toggleTopic = (topicId: TopicId) => {
    setTopics((prev) =>
      prev.includes(topicId) ? prev.filter((id) => id !== topicId) : [...prev, topicId]
    );
  };

  const handleSubmit = async () => {
    if (topics.length === 0) {
      setError("Pick at least one focus topic.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await onComplete({ track, focus_topics: topics, depth_level: depth });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save preferences.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 backdrop-blur-[4px]">
      <div className="relative w-full max-w-[540px] overflow-hidden rounded-jk-lg border border-edge-strong bg-surface shadow-jk-xl">
        {/* Progress Bar */}
        <div className="flex h-1.5 w-full bg-surface-2">
          <div
            className="bg-ink transition-all duration-300"
            style={{ width: `${(step / 3) * 100}%` }}
          />
        </div>

        <div className="p-6 sm:p-7">
          {/* Header */}
          <div className="mb-6 flex items-start justify-between">
            <div>
              <div className="mb-2 inline-flex items-center gap-1.5 rounded-full border border-[#141210]/15 bg-jk-yellow px-2.5 py-0.5 text-[11px] font-bold text-[#141210]">
                <Sparkles className="h-3 w-3" />
                Step {step} of 3 &middot; No sign-up required
              </div>
              <h2 className="text-[24px] font-extrabold leading-tight tracking-[-0.025em] text-ink">
                {step === 1 && "Choose your primary perspective"}
                {step === 2 && "Select your core topics"}
                {step === 3 && "Set your technical depth"}
              </h2>
              <p className="mt-1.5 text-[13px] leading-relaxed text-ink-3">
                {step === 1 &&
                  "Switch between IC Technical and Leader Executive briefs in one click anytime."}
                {step === 2 &&
                  "Your feed balances 60% core topics, 25% cross-skill discovery, and 15% trending."}
                {step === 3 &&
                  "Our recommender continuously calibrates per-topic depth from your feedback."}
              </p>
            </div>
            {dismissible && onClose && (
              <button
                type="button"
                onClick={onClose}
                aria-label="Close"
                className="rounded-jk-sm border border-edge bg-field p-1.5 text-ink-3 hover:border-edge-strong hover:text-ink"
              >
                <X className="h-4 w-4" />
              </button>
            )}
          </div>

          {/* Step 1: Track */}
          {step === 1 && (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <button
                type="button"
                onClick={() => setTrack("ic")}
                className={`flex flex-col items-start rounded-jk border p-4 text-left transition-all ${
                  track === "ic"
                    ? "border-ink bg-paper-2 shadow-jk"
                    : "border-edge bg-field hover:border-edge-strong"
                }`}
              >
                <div className="flex w-full items-center justify-between">
                  <span className="flex h-10 w-10 items-center justify-center rounded-jk bg-jk-blue text-[#141210] shadow-jk-sm">
                    <Code2 className="h-5 w-5" />
                  </span>
                  {track === "ic" && (
                    <span className="flex h-6 w-6 items-center justify-center rounded-full bg-ink text-paper">
                      <Check className="h-3.5 w-3.5 stroke-[3]" />
                    </span>
                  )}
                </div>
                <h3 className="mt-3.5 text-[14px] font-extrabold text-ink">
                  Individual Contributor
                </h3>
                <p className="mt-1 text-[12px] leading-relaxed text-ink-3">
                  Architecture mechanics, code &amp; SQL patterns, GPU kernels, and trade-offs.
                </p>
              </button>

              <button
                type="button"
                onClick={() => setTrack("leader")}
                className={`flex flex-col items-start rounded-jk border p-4 text-left transition-all ${
                  track === "leader"
                    ? "border-ink bg-paper-2 shadow-jk"
                    : "border-edge bg-field hover:border-edge-strong"
                }`}
              >
                <div className="flex w-full items-center justify-between">
                  <span className="flex h-10 w-10 items-center justify-center rounded-jk bg-jk-yellow text-[#141210] shadow-jk-sm">
                    <Briefcase className="h-5 w-5" />
                  </span>
                  {track === "leader" && (
                    <span className="flex h-6 w-6 items-center justify-center rounded-full bg-ink text-paper">
                      <Check className="h-3.5 w-3.5 stroke-[3]" />
                    </span>
                  )}
                </div>
                <h3 className="mt-3.5 text-[14px] font-extrabold text-ink">
                  Tech &amp; AI Leader
                </h3>
                <p className="mt-1 text-[12px] leading-relaxed text-ink-3">
                  Executive briefs on unit economics, build-vs-buy, FinOps, and AI governance.
                </p>
              </button>
            </div>
          )}

          {/* Step 2: Focus Topics */}
          {step === 2 && (
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
              {TOPICS.map((item) => {
                const selected = topics.includes(item.id);
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => toggleTopic(item.id)}
                    className={`flex items-start justify-between rounded-jk border p-3.5 text-left transition-all ${
                      selected
                        ? "border-ink bg-paper-2 shadow-jk-sm"
                        : "border-edge bg-field hover:border-edge-strong"
                    }`}
                  >
                    <div className="flex items-start gap-2.5 pr-2">
                      <span
                        className="mt-0.5 h-3.5 w-3.5 shrink-0 rounded-[4px] border border-[#141210]/15"
                        style={{ backgroundColor: item.pastelBg }}
                      />
                      <div>
                        <div className="text-[13px] font-bold text-ink">{item.label}</div>
                        <div className="mt-0.5 text-[11px] leading-snug text-ink-3">
                          {item.description}
                        </div>
                      </div>
                    </div>
                    <div
                      className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-[5px] border ${
                        selected
                          ? "border-ink bg-ink text-paper"
                          : "border-edge-strong bg-surface"
                      }`}
                    >
                      {selected && <Check className="h-3.5 w-3.5 stroke-[3]" />}
                    </div>
                  </button>
                );
              })}
            </div>
          )}

          {/* Step 3: Depth */}
          {step === 3 && (
            <div className="space-y-2.5">
              {DEPTH_LEVELS.map((lvl) => {
                const selected = depth === lvl.value;
                return (
                  <button
                    key={lvl.value}
                    type="button"
                    onClick={() => setDepth(lvl.value)}
                    className={`flex w-full items-center justify-between rounded-jk border px-4 py-3.5 text-left transition-all ${
                      selected
                        ? "border-ink bg-paper-2 shadow-jk-sm"
                        : "border-edge bg-field hover:border-edge-strong"
                    }`}
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-[14px] font-bold text-ink">{lvl.label}</span>
                        <span className="rounded bg-surface-2 px-1.5 py-0.5 font-mono text-[10px] font-bold text-ink-2">
                          L{lvl.value}
                        </span>
                      </div>
                      <div className="mt-0.5 text-[12px] text-ink-3">{lvl.description}</div>
                    </div>
                    <div
                      className={`ml-3 flex h-5 w-5 shrink-0 items-center justify-center rounded-full border ${
                        selected ? "border-ink bg-ink text-paper" : "border-edge-strong"
                      }`}
                    >
                      {selected && <Check className="h-3.5 w-3.5 stroke-[3]" />}
                    </div>
                  </button>
                );
              })}
            </div>
          )}

          {error && (
            <p className="mt-4 rounded-jk border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs font-medium text-red-700">
              {error}
            </p>
          )}

          {/* Footer */}
          <div className="mt-7 flex items-center justify-between">
            {step > 1 ? (
              <button
                type="button"
                onClick={() => setStep((s) => (s === 3 ? 2 : 1))}
                className="inline-flex items-center gap-1.5 rounded-jk border border-edge bg-field px-3.5 py-2 text-xs font-bold text-ink-2 hover:border-edge-strong hover:text-ink"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                Back
              </button>
            ) : (
              <div />
            )}

            {step < 3 ? (
              <button
                type="button"
                disabled={step === 2 && topics.length === 0}
                onClick={() => setStep((s) => (s === 1 ? 2 : 3))}
                className="inline-flex items-center gap-2 rounded-jk bg-ink px-5 py-2.5 text-xs font-bold text-paper shadow-jk-sm transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
              >
                Continue
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            ) : (
              <button
                type="button"
                disabled={submitting}
                onClick={handleSubmit}
                className="inline-flex items-center gap-2 rounded-jk border border-[#141210]/15 bg-jk-yellow px-6 py-2.5 text-xs font-extrabold text-[#141210] shadow-jk-sm transition hover:brightness-95 disabled:opacity-50"
              >
                {submitting ? "Building feed..." : "Launch Workspace"}
                <Sparkles className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
