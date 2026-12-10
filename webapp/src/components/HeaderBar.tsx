import {
  Briefcase,
  Code2,
  Cpu,
  LayoutGrid,
  Menu,
  Moon,
  PanelLeftOpen,
  RefreshCw,
  Rows3,
  Settings,
  Sun,
} from "lucide-react";
import {
  TOPIC_MAP,
  type LLMConfigResponse,
  type SectionMode,
  type TopicId,
  type TrackType,
  type ViewMode,
} from "@/types/pulse";

interface HeaderBarProps {
  activeSection: SectionMode;
  selectedTopic: TopicId | "all";
  activePlaybookTitle?: string | null;
  activeTrack: TrackType;
  onTrackChange: (track: TrackType) => void;
  viewMode: ViewMode;
  onViewModeChange: (mode: ViewMode) => void;
  theme: "light" | "dark";
  onToggleTheme: () => void;
  loading: boolean;
  onRefresh: () => void;
  onOpenSearch: () => void;
  onOpenPreferences: () => void;
  llmConfig: LLMConfigResponse | null;
  onOpenLLMSettings: () => void;
  sidebarCollapsed: boolean;
  onExpandSidebar: () => void;
  onOpenMobileNav: () => void;
}

export function HeaderBar({
  activeSection,
  selectedTopic,
  activePlaybookTitle,
  activeTrack,
  onTrackChange,
  viewMode,
  onViewModeChange,
  theme,
  onToggleTheme,
  loading,
  onRefresh,
  onOpenSearch,
  onOpenPreferences,
  llmConfig,
  onOpenLLMSettings,
  sidebarCollapsed,
  onExpandSidebar,
  onOpenMobileNav,
}: HeaderBarProps) {
  const sectionLabel =
    activeSection === "playbook" && activePlaybookTitle
      ? activePlaybookTitle
      : selectedTopic !== "all"
      ? TOPIC_MAP[selectedTopic]?.label ?? selectedTopic
      : activeSection === "feed"
      ? "Dashboard"
      : activeSection === "daily"
      ? "Daily 5 Pulse"
      : activeSection === "trending"
      ? "Trending"
      : activeSection === "radar"
      ? "Skill Radar"
      : "Saved Library";

  return (
    <header className="sticky top-0 z-20 h-[54px] border-b border-edge bg-paper/90 backdrop-blur-md">
      <div className="flex h-full items-center justify-between gap-3 px-4 sm:px-6">
        <div className="flex min-w-0 items-center gap-2.5">
          <button
            type="button"
            onClick={onOpenMobileNav}
            aria-label="Open menu"
            className="flex h-8 w-8 items-center justify-center rounded-jk-sm border border-edge bg-field text-ink-2 shadow-jk-sm hover:border-edge-strong hover:text-ink lg:hidden"
          >
            <Menu className="h-4 w-4" />
          </button>

          {sidebarCollapsed && (
            <button
              type="button"
              onClick={onExpandSidebar}
              title="Expand sidebar"
              aria-label="Expand sidebar"
              className="hidden h-8 w-8 items-center justify-center rounded-jk-sm border border-edge bg-field text-ink-2 shadow-jk-sm hover:border-edge-strong hover:text-ink lg:flex"
            >
              <PanelLeftOpen className="h-4 w-4" />
            </button>
          )}

          <div className="flex items-center gap-2.5 text-[13px]">
            <span className="max-w-[200px] truncate font-semibold text-ink-2 sm:max-w-xs">
              {sectionLabel}
            </span>
            <span className="hidden h-3.5 w-[1px] bg-edge sm:inline-block" />
            <button
              type="button"
              onClick={onOpenSearch}
              className="hidden items-center gap-1.5 rounded-jk-sm px-1.5 py-1 text-ink-3 transition hover:bg-surface-2 hover:text-ink sm:inline-flex"
            >
              <kbd className="jk-kbd">Ctrl</kbd>
              <kbd className="jk-kbd">K</kbd>
              <span className="font-semibold text-ink">search</span>
            </button>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <div
            role="tablist"
            aria-label="Perspective track"
            className="flex items-center rounded-jk border border-edge bg-surface-2/80 p-0.5 shadow-jk-sm"
          >
            <button
              type="button"
              role="tab"
              aria-selected={activeTrack === "ic"}
              onClick={() => onTrackChange("ic")}
              className={`inline-flex items-center gap-1.5 rounded-[7px] px-2.5 py-1 text-[12px] font-bold transition-all ${
                activeTrack === "ic"
                  ? "bg-ink text-paper shadow-jk-sm"
                  : "text-ink-3 hover:text-ink"
              }`}
            >
              <Code2 className="h-3.5 w-3.5" />
              <span>IC</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={activeTrack === "leader"}
              onClick={() => onTrackChange("leader")}
              className={`inline-flex items-center gap-1.5 rounded-[7px] px-2.5 py-1 text-[12px] font-bold transition-all ${
                activeTrack === "leader"
                  ? "bg-ink text-paper shadow-jk-sm"
                  : "text-ink-3 hover:text-ink"
              }`}
            >
              <Briefcase className="h-3.5 w-3.5" />
              <span>Leader</span>
            </button>
          </div>

          <button
            type="button"
            onClick={onRefresh}
            title="Refresh vector-ranked feed"
            className="hidden items-center gap-1.5 rounded-jk-sm border border-[#141210]/15 bg-jk-mint px-2.5 py-1.5 text-[12px] font-bold text-[#141210] shadow-jk-sm transition hover:brightness-95 md:inline-flex"
          >
            {loading ? (
              <RefreshCw className="h-3 w-3 animate-spin" />
            ) : (
              <span className="h-2 w-2 rounded-full border border-[#141210]/50 bg-white/70" />
            )}
            Ranked
          </button>

          <div className="hidden items-center rounded-jk-sm border border-edge bg-field p-0.5 shadow-jk-sm sm:flex">
            <button
              type="button"
              onClick={() => onViewModeChange("grid")}
              title="Visual Grid View"
              className={`flex h-7 w-7 items-center justify-center rounded-[5px] transition ${
                viewMode === "grid" ? "bg-ink text-paper" : "text-ink-3 hover:text-ink"
              }`}
            >
              <LayoutGrid className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={() => onViewModeChange("stream")}
              title="Focus Stream View"
              className={`flex h-7 w-7 items-center justify-center rounded-[5px] transition ${
                viewMode === "stream" ? "bg-ink text-paper" : "text-ink-3 hover:text-ink"
              }`}
            >
              <Rows3 className="h-3.5 w-3.5" />
            </button>
          </div>

          <button
            type="button"
            onClick={onOpenLLMSettings}
            title={
              llmConfig
                ? `AI Engine: ${llmConfig.providers[llmConfig.active_provider]?.label} (${llmConfig.active_model})`
                : "Configure AI Provider (Claude / OpenAI / Gemini)"
            }
            className="inline-flex h-8 items-center gap-1.5 rounded-jk-sm border border-edge bg-field px-2.5 text-[11.5px] font-bold text-ink shadow-jk-sm transition hover:border-edge-strong"
          >
            <span
              className={`h-2 w-2 rounded-full ${
                llmConfig?.active_configured ? "bg-emerald-500" : "bg-amber-500"
              }`}
            />
            <Cpu className="h-3.5 w-3.5 text-ink-2" />
            <span className="hidden sm:inline">
              {llmConfig
                ? llmConfig.providers[llmConfig.active_provider]?.short_label ?? "Claude"
                : "Claude"}
            </span>
          </button>

          <button
            type="button"
            onClick={onToggleTheme}
            title={`Switch to ${theme === "light" ? "dark" : "light"} mode`}
            aria-label="Toggle color theme"
            className="flex h-8 w-8 items-center justify-center rounded-jk-sm border border-edge bg-field text-ink-2 shadow-jk-sm transition hover:border-edge-strong hover:text-ink"
          >
            {theme === "light" ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
          </button>

          <button
            type="button"
            onClick={onOpenPreferences}
            title="Feed preferences"
            aria-label="Feed preferences"
            className="flex h-8 w-8 items-center justify-center rounded-jk-sm border border-edge bg-field text-ink-2 shadow-jk-sm transition hover:border-edge-strong hover:text-ink"
          >
            <Settings className="h-4 w-4" />
          </button>
        </div>
      </div>
    </header>
  );
}
