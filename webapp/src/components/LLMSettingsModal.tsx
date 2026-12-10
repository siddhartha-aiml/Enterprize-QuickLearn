import { useEffect, useState } from "react";
import {
  Check,
  Cpu,
  Eye,
  EyeOff,
  KeyRound,
  Loader2,
  PlugZap,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import { testLLMConnection, updateLLMConfig } from "@/lib/api";
import type {
  EmbeddingProviderId,
  LLMConfigResponse,
  LLMProviderId,
  LLMTestResponse,
} from "@/types/pulse";

interface LLMSettingsModalProps {
  config: LLMConfigResponse;
  onClose: () => void;
  onSaved: (updated: LLMConfigResponse) => void;
}

const PROVIDER_ORDER: LLMProviderId[] = ["claude", "openai", "gemini"];

const PROVIDER_ACCENT: Record<LLMProviderId, string> = {
  claude: "#f6dc84",
  openai: "#d6ecaa",
  gemini: "#a9b5ef",
};

export function LLMSettingsModal({ config, onClose, onSaved }: LLMSettingsModalProps) {
  const [activeProvider, setActiveProvider] = useState<LLMProviderId>(config.active_provider);
  const [models, setModels] = useState<Record<LLMProviderId, string>>({
    claude: config.providers.claude?.selected_model || "claude-sonnet-5-5",
    openai: config.providers.openai?.selected_model || "gpt-4.1",
    gemini: config.providers.gemini?.selected_model || "gemini-2.5-flash",
  });
  const [apiKeyDrafts, setApiKeyDrafts] = useState<Record<LLMProviderId, string>>({
    claude: "",
    openai: "",
    gemini: "",
  });
  const [clearKeys, setClearKeys] = useState<Set<LLMProviderId>>(new Set());
  const [showKey, setShowKey] = useState(false);
  const [embeddingProvider, setEmbeddingProvider] = useState<EmbeddingProviderId>(
    config.embedding_provider
  );

  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<LLMTestResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setTestResult(null);
    setError(null);
  }, [activeProvider]);

  const currentProviderInfo = config.providers[activeProvider];
  const currentModel = models[activeProvider];
  const isPresetModel = currentProviderInfo.models.some((m) => m.id === currentModel);
  const hasDraftKey = apiKeyDrafts[activeProvider].trim().length > 0;
  const isCleared = clearKeys.has(activeProvider);

  const handleTest = async () => {
    setTesting(true);
    setTestResult(null);
    setError(null);
    try {
      const res = await testLLMConnection({
        provider: activeProvider,
        model: currentModel.trim() || currentProviderInfo.default_model,
        api_key: hasDraftKey ? apiKeyDrafts[activeProvider].trim() : undefined,
      });
      setTestResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not test connection.");
    } finally {
      setTesting(false);
    }
  };

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    try {
      const apiKeysPayload: Partial<Record<LLMProviderId, string>> = {};
      for (const p of PROVIDER_ORDER) {
        const draft = apiKeyDrafts[p].trim();
        if (draft) apiKeysPayload[p] = draft;
      }

      const updated = await updateLLMConfig({
        active_provider: activeProvider,
        models,
        api_keys: Object.keys(apiKeysPayload).length > 0 ? apiKeysPayload : undefined,
        clear_api_keys: clearKeys.size > 0 ? Array.from(clearKeys) : undefined,
        embedding_provider: embeddingProvider,
      });
      onSaved(updated);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save AI model settings.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4 backdrop-blur-[4px]"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="relative max-h-[90vh] w-full max-w-[640px] overflow-y-auto rounded-jk-lg border border-edge-strong bg-surface shadow-jk-xl">
        <div className="p-6 sm:p-7">
          {/* Header */}
          <div className="flex items-start justify-between gap-4">
            <div>
              <div className="mb-2 inline-flex items-center gap-1.5 rounded-full border border-[#141210]/15 bg-jk-yellow px-2.5 py-0.5 text-[11px] font-bold text-[#141210]">
                <Cpu className="h-3 w-3" />
                Multi-Provider AI Engine
              </div>
              <h2 className="text-[22px] font-extrabold tracking-[-0.025em] text-ink">
                AI Model &amp; Provider Settings
              </h2>
              <p className="mt-1 text-[12.5px] leading-relaxed text-ink-3">
                Switch freely between <strong className="text-ink">Claude</strong>,{" "}
                <strong className="text-ink">OpenAI</strong>, and{" "}
                <strong className="text-ink">Gemini</strong> for URL-to-Deck synthesis and daily
                feed ingestion. Changes apply immediately.
              </p>
            </div>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close AI settings"
              className="rounded-jk-sm border border-edge bg-field p-1.5 text-ink-3 hover:border-edge-strong hover:text-ink"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          {/* Provider Selector Cards */}
          <div className="mt-5">
            <label className="text-[11px] font-extrabold uppercase tracking-wider text-ink-3">
              Active LLM Provider
            </label>
            <div className="mt-2 grid grid-cols-1 gap-2.5 sm:grid-cols-3">
              {PROVIDER_ORDER.map((pid) => {
                const info = config.providers[pid];
                if (!info) return null;
                const selected = activeProvider === pid;
                const willBeConfigured =
                  apiKeyDrafts[pid].trim().length > 0 ||
                  (info.configured && !(clearKeys.has(pid) && info.key_source === "ui"));
                return (
                  <button
                    key={pid}
                    type="button"
                    onClick={() => setActiveProvider(pid)}
                    className={`flex flex-col items-start rounded-jk border p-3.5 text-left transition-all ${
                      selected
                        ? "border-ink bg-paper-2 shadow-jk"
                        : "border-edge bg-field hover:border-edge-strong"
                    }`}
                  >
                    <div className="flex w-full items-center justify-between gap-2">
                      <span
                        className="rounded-[5px] border border-[#141210]/15 px-2 py-0.5 text-[11px] font-extrabold text-[#141210]"
                        style={{ backgroundColor: PROVIDER_ACCENT[pid] }}
                      >
                        {info.short_label}
                      </span>
                      {selected && (
                        <span className="flex h-5 w-5 items-center justify-center rounded-full bg-ink text-paper">
                          <Check className="h-3 w-3 stroke-[3]" />
                        </span>
                      )}
                    </div>
                    <div className="mt-2.5 truncate text-[12px] font-bold text-ink">
                      {models[pid]}
                    </div>
                    <div className="mt-1 inline-flex items-center gap-1.5 text-[11px] font-medium text-ink-3">
                      <span
                        className={`h-2 w-2 rounded-full ${
                          willBeConfigured ? "bg-emerald-500" : "bg-amber-500"
                        }`}
                      />
                      {willBeConfigured ? "Key configured" : "Key needed"}
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Model Selection for Active Provider */}
          <div className="mt-5 rounded-jk border border-edge bg-paper-2/60 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <label className="text-[11px] font-extrabold uppercase tracking-wider text-ink-3">
                {currentProviderInfo.label} Model
              </label>
              <span className="font-mono text-[11px] text-ink-3">
                Default: {currentProviderInfo.default_model}
              </span>
            </div>

            <div className="mt-2.5 grid grid-cols-1 gap-2 sm:grid-cols-2">
              {currentProviderInfo.models.map((opt) => {
                const isSelected = currentModel === opt.id;
                return (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() =>
                      setModels((prev) => ({
                        ...prev,
                        [activeProvider]: opt.id,
                      }))
                    }
                    className={`rounded-jk-sm border px-3 py-2 text-left transition ${
                      isSelected
                        ? "border-ink bg-field shadow-jk-sm"
                        : "border-edge bg-surface hover:border-edge-strong"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[12.5px] font-bold text-ink">{opt.label}</span>
                      {isSelected && <Check className="h-3.5 w-3.5 text-ink" />}
                    </div>
                    <div className="mt-0.5 font-mono text-[10.5px] text-ink-3">{opt.id}</div>
                    <div className="mt-0.5 text-[11px] text-ink-3">{opt.note}</div>
                  </button>
                );
              })}
            </div>

            <div className="mt-3">
              <label className="block text-[11px] font-semibold text-ink-2">
                Custom Model ID {isPresetModel ? "(or pick a preset above)" : "(custom active)"}
              </label>
              <input
                type="text"
                value={currentModel}
                onChange={(e) =>
                  setModels((prev) => ({
                    ...prev,
                    [activeProvider]: e.target.value,
                  }))
                }
                placeholder={currentProviderInfo.default_model}
                className="mt-1 h-9 w-full rounded-jk-sm border border-edge bg-field px-3 font-mono text-[12px] text-ink outline-none focus:border-ink"
              />
            </div>
          </div>

          {/* API Key Input for Selected Provider */}
          <div className="mt-4 rounded-jk border border-edge bg-paper-2/60 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <label className="inline-flex items-center gap-1.5 text-[11px] font-extrabold uppercase tracking-wider text-ink-3">
                <KeyRound className="h-3.5 w-3.5" />
                {currentProviderInfo.short_label} API Key
              </label>
              <span className="font-mono text-[11px] text-ink-3">
                env: {currentProviderInfo.env_var}
              </span>
            </div>

            {currentProviderInfo.configured && !isCleared && !hasDraftKey && (
              <div className="mt-2 flex flex-wrap items-center justify-between gap-2 rounded-jk-sm border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 text-[12px]">
                <span className="font-medium text-ink">
                  Active key: <code className="font-mono font-bold">{currentProviderInfo.key_hint}</code>{" "}
                  <span className="text-ink-3">
                    ({currentProviderInfo.key_source === "ui" ? "saved in app" : "from .env"})
                  </span>
                </span>
                {currentProviderInfo.key_source === "ui" && (
                  <button
                    type="button"
                    onClick={() =>
                      setClearKeys((prev) => {
                        const next = new Set(prev);
                        next.add(activeProvider);
                        return next;
                      })
                    }
                    className="inline-flex items-center gap-1 rounded px-2 py-0.5 text-[11px] font-bold text-red-700 hover:bg-red-500/10"
                  >
                    <Trash2 className="h-3 w-3" />
                    Remove
                  </button>
                )}
              </div>
            )}

            <div className="mt-2.5 flex items-center gap-2">
              <div className="relative flex-1">
                <input
                  type={showKey ? "text" : "password"}
                  value={apiKeyDrafts[activeProvider]}
                  onChange={(e) => {
                    const val = e.target.value;
                    setApiKeyDrafts((prev) => ({ ...prev, [activeProvider]: val }));
                    if (val.trim()) {
                      setClearKeys((prev) => {
                        const next = new Set(prev);
                        next.delete(activeProvider);
                        return next;
                      });
                    }
                  }}
                  placeholder={
                    currentProviderInfo.configured && !isCleared
                      ? "Leave blank to keep existing key, or paste a new key..."
                      : `Paste your ${currentProviderInfo.env_var} here (or set it in .env)`
                  }
                  className="h-9 w-full rounded-jk-sm border border-edge bg-field pl-3 pr-9 font-mono text-[12px] text-ink outline-none focus:border-ink"
                />
                <button
                  type="button"
                  onClick={() => setShowKey((s) => !s)}
                  aria-label={showKey ? "Hide API key" : "Show API key"}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-ink-3 hover:text-ink"
                >
                  {showKey ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                </button>
              </div>
              <button
                type="button"
                disabled={testing}
                onClick={() => void handleTest()}
                className="inline-flex h-9 shrink-0 items-center gap-1.5 rounded-jk-sm border border-edge bg-field px-3 text-[12px] font-bold text-ink shadow-jk-sm transition hover:border-edge-strong disabled:opacity-50"
              >
                {testing ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <PlugZap className="h-3.5 w-3.5" />
                )}
                Test
              </button>
            </div>

            {testResult && (
              <div
                className={`mt-2.5 rounded-jk-sm border px-3 py-2 text-[12px] font-medium ${
                  testResult.ok
                    ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-800 dark:text-emerald-300"
                    : "border-red-500/30 bg-red-500/10 text-red-700 dark:text-red-300"
                }`}
              >
                {testResult.message}
              </div>
            )}
          </div>

          {/* Embeddings Preference */}
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-jk border border-edge bg-paper-2/40 px-4 py-3">
            <div>
              <div className="text-[12px] font-bold text-ink">Vector Embeddings Backend</div>
              <div className="text-[11px] text-ink-3">
                Claude uses the built-in 768-dim local semantic embedder automatically unless OpenAI
                or Gemini embeddings are chosen.
              </div>
            </div>
            <select
              value={embeddingProvider}
              onChange={(e) => setEmbeddingProvider(e.target.value as EmbeddingProviderId)}
              aria-label="Embedding provider"
              className="h-9 rounded-jk-sm border border-edge bg-field px-3 text-[12px] font-semibold text-ink outline-none focus:border-ink"
            >
              <option value="auto">Auto (recommended)</option>
              <option value="local">Built-in Local (768d)</option>
              <option value="openai">OpenAI (text-embedding-3-small)</option>
              <option value="gemini">Gemini (gemini-embedding-001)</option>
            </select>
          </div>

          {error && (
            <p className="mt-4 rounded-jk-sm border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs font-medium text-red-700">
              {error}
            </p>
          )}

          {/* Footer */}
          <div className="mt-6 flex items-center justify-end gap-2.5">
            <button
              type="button"
              onClick={onClose}
              className="rounded-jk border border-edge bg-field px-4 py-2 text-xs font-bold text-ink-2 hover:border-edge-strong hover:text-ink"
            >
              Cancel
            </button>
            <button
              type="button"
              disabled={saving}
              onClick={() => void handleSave()}
              className="inline-flex items-center gap-2 rounded-jk border border-[#141210]/15 bg-jk-yellow px-5 py-2 text-xs font-extrabold text-[#141210] shadow-jk-sm transition hover:brightness-95 disabled:opacity-50"
            >
              {saving ? (
                <>
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  Saving...
                </>
              ) : (
                <>
                  <Sparkles className="h-3.5 w-3.5" />
                  Save AI Settings
                </>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
