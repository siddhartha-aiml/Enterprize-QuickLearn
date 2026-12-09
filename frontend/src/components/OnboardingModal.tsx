"use client";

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
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/85 p-4 backdrop-blur-sm">
      <div className="relative w-full max-w-[440px] overflow-hidden rounded-2xl border border-slate-800 bg-[#0d1424] shadow-2xl shadow-black/60">
        {/* Progress bar */}
        <div className="flex h-1 w-full bg-slate-800">
          <div
            className="bg-gradient-to-r from-sky-400 to-indigo-500 transition-all duration-300"
            style={{ width: `${(step / 3) * 100}%` }}
          />
        </div>

        <div className="p-6">
          {/* Header */}
          <div className="mb-5 flex items-start justify-between">
            <div>
              <div className="mb-1 inline-flex items-center gap-1.5 rounded-full bg-sky-500/10 px-2.5 py-0.5 text-[11px] font-semibold text-sky-400">
                <Sparkles className="h-3 w-3" />
                Step {step} of 3
              </div>
              <h2 className="text-xl font-bold text-slate-50">
                {step === 1 && "Choose your learning lens"}
                {step === 2 && "Select your focus topics"}
                {step === 3 && "Set your starting depth"}
              </h2>
              <p className="mt-1 text-xs text-slate-400">
                {step === 1 && "Switch between IC and Leader perspectives anytime from the top bar."}
                {step === 2 && "We balance 60% core topics, 25% cross-skill discovery, and 15% trending."}
                {step === 3 && "Calibrate per topic anytime using the quick buttons below each post."}
              </p>
            </div>
            {dismissible && onClose && (
              <button
                type="button"
                onClick={onClose}
                aria-label="Close"
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-slate-100"
              >
                <X className="h-4 w-4" />
              </button>
            )}
          </div>

          {/* Step 1: Track */}
          {step === 1 && (
            <div className="space-y-3">
              <button
                type="button"
                onClick={() => setTrack("ic")}
                className={`flex w-full items-start gap-3.5 rounded-xl border p-4 text-left transition-all ${
                  track === "ic"
                    ? "border-sky-400 bg-sky-500/10 ring-1 ring-sky-400/40"
                    : "border-slate-800 bg-slate-900/60 hover:border-slate-700"
                }`}
              >
                <div className="mt-0.5 flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-sky-500/20 text-sky-400">
                  <Code2 className="h-5 w-5" />
                </div>
                <div className="flex-1">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-100">Individual Contributor (IC)</span>
                    {track === "ic" && <Check className="h-4 w-4 text-sky-400" />}
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-400">
                    Deep architectural mechanics, code & SQL patterns, benchmarks, and production trade-offs.
                  </p>
                </div>
              </button>

              <button
                type="button"
                onClick={() => setTrack("leader")}
                className={`flex w-full items-start gap-3.5 rounded-xl border p-4 text-left transition-all ${
                  track === "leader"
                    ? "border-amber-400 bg-amber-500/10 ring-1 ring-amber-400/40"
                    : "border-slate-800 bg-slate-900/60 hover:border-slate-700"
                }`}
              >
                <div className="mt-0.5 flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-amber-500/20 text-amber-400">
                  <Briefcase className="h-5 w-5" />
                </div>
                <div className="flex-1">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-100">Tech & AI Leader</span>
                    {track === "leader" && <Check className="h-4 w-4 text-amber-400" />}
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-400">
                    Executive briefs on ROI, build-vs-buy, FinOps, AI governance, and org adoption roadmaps.
                  </p>
                </div>
              </button>
            </div>
          )}

          {/* Step 2: Focus Topics */}
          {step === 2 && (
            <div className="space-y-2.5">
              {TOPICS.map((item) => {
                const selected = topics.includes(item.id);
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => toggleTopic(item.id)}
                    className={`flex w-full items-center justify-between rounded-xl border px-4 py-3 text-left transition-all ${
                      selected
                        ? "border-sky-400 bg-sky-500/10"
                        : "border-slate-800 bg-slate-900/60 hover:border-slate-700"
                    }`}
                  >
                    <div>
                      <div className="text-sm font-semibold text-slate-100">{item.label}</div>
                      <div className="text-xs text-slate-400">{item.description}</div>
                    </div>
                    <div
                      className={`ml-3 flex h-5 w-5 shrink-0 items-center justify-center rounded-md border ${
                        selected
                          ? "border-sky-400 bg-sky-400 text-slate-950"
                          : "border-slate-700 bg-slate-950"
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
                    className={`flex w-full items-center justify-between rounded-xl border px-4 py-3.5 text-left transition-all ${
                      selected
                        ? "border-indigo-400 bg-indigo-500/15"
                        : "border-slate-800 bg-slate-900/60 hover:border-slate-700"
                    }`}
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-semibold text-slate-100">{lvl.label}</span>
                        <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                          L{lvl.value}
                        </span>
                      </div>
                      <div className="mt-0.5 text-xs text-slate-400">{lvl.description}</div>
                    </div>
                    <div
                      className={`ml-3 flex h-5 w-5 shrink-0 items-center justify-center rounded-full border ${
                        selected ? "border-indigo-400 bg-indigo-400 text-slate-950" : "border-slate-700"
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
            <p className="mt-3 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
              {error}
            </p>
          )}

          {/* Footer buttons */}
          <div className="mt-6 flex items-center justify-between">
            {step > 1 ? (
              <button
                type="button"
                onClick={() => setStep((s) => (s === 3 ? 2 : 1))}
                className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-xs font-semibold text-slate-300 hover:bg-slate-800"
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
                className="inline-flex items-center gap-1.5 rounded-lg bg-sky-500 px-4 py-2 text-xs font-bold text-slate-950 transition hover:bg-sky-400 disabled:cursor-not-allowed disabled:opacity-40"
              >
                Continue
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            ) : (
              <button
                type="button"
                disabled={submitting}
                onClick={handleSubmit}
                className="inline-flex items-center gap-1.5 rounded-lg bg-gradient-to-r from-sky-400 to-indigo-400 px-5 py-2 text-xs font-bold text-slate-950 transition hover:opacity-95 disabled:opacity-50"
              >
                {submitting ? "Personalizing..." : "Start Learning"}
                <Sparkles className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
