import {
  BrainCircuit,
  CalendarCheck,
  ChevronRight,
  Cloud,
  Cpu,
  Database,
  Flame,
  FlaskConical,
  Home,
  Layers,
  Network,
  PanelLeftClose,
  Radar,
  Search,
  SlidersHorizontal,
  Star,
  Workflow,
  X,
} from "lucide-react";
import {
  DEPTH_LABELS,
  TOPICS,
  type PlaybookItem,
  type Profile,
  type SectionMode,
  type TopicId,
} from "@/types/pulse";

interface SidebarProps {
  activeSection: SectionMode;
  onSelectSection: (section: SectionMode) => void;
  selectedTopic: TopicId | "all";
  onSelectTopic: (topic: TopicId | "all") => void;
  selectedPlaybookId: string | null;
  onSelectPlaybook: (playbookId: string) => void;
  playbooks: PlaybookItem[];
  topicCounts: Record<string, number>;
  bookmarkCount: number;
  dailyProgressLabel: string;
  profile: Profile | null;
  onOpenSearch: () => void;
  onOpenPreferences: () => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

const TOPIC_ICONS: Record<TopicId, typeof Cpu> = {
  ai_engineering: Cpu,
  data_engineering: Database,
  system_design: Network,
  ml_ds: BrainCircuit,
  applied_ai_research: FlaskConical,
  devops_mlops: Workflow,
  cloud_platforms: Cloud,
};

export function Sidebar({
  activeSection,
  onSelectSection,
  selectedTopic,
  onSelectTopic,
  selectedPlaybookId,
  onSelectPlaybook,
  playbooks,
  topicCounts,
  bookmarkCount,
  dailyProgressLabel,
  profile,
  onOpenSearch,
  onOpenPreferences,
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
}: SidebarProps) {
  const navItems: { id: SectionMode; label: string; icon: typeof Home; badge?: string }[] = [
    { id: "feed", label: "Home", icon: Home },
    { id: "daily", label: "Daily 5", icon: CalendarCheck, badge: dailyProgressLabel },
    { id: "trending", label: "Trending", icon: Flame },
    { id: "bookmarks", label: "Saved", icon: Star, badge: bookmarkCount > 0 ? String(bookmarkCount) : undefined },
    { id: "radar", label: "Skill Radar", icon: Radar },
  ];

  const innerContent = (
    <div className="flex h-full flex-col justify-between">
      <div className="flex min-h-0 flex-1 flex-col">
        {/* Brand Row */}
        <div className="flex h-[54px] shrink-0 items-center justify-between border-b border-edge px-3.5">
          <button
            type="button"
            onClick={() => {
              onSelectSection("feed");
              onSelectTopic("all");
              onCloseMobile();
            }}
            className="flex items-center gap-2.5 text-left focus:outline-none"
          >
            <span className="grid h-7 w-7 grid-cols-2 gap-[2.5px] rounded-[7px] bg-ink p-[4.5px] shadow-jk-sm">
              <span className="rounded-[2px] bg-jk-yellow" />
              <span className="rounded-[2px] bg-jk-blue" />
              <span className="rounded-[2px] bg-jk-mint" />
              <span className="rounded-[2px] bg-jk-coral" />
            </span>
            <span className="text-[14px] font-black tracking-[0.04em] text-ink">
              QUARKS PULSE
            </span>
          </button>

          <button
            type="button"
            onClick={onToggleCollapse}
            title="Collapse sidebar"
            aria-label="Collapse sidebar"
            className="hidden h-7 w-7 items-center justify-center rounded-jk-sm border border-transparent text-ink-3 transition hover:border-edge hover:bg-field hover:text-ink lg:flex"
          >
            <PanelLeftClose className="h-4 w-4" />
          </button>

          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Close menu"
            className="flex h-7 w-7 items-center justify-center rounded-jk-sm text-ink-3 hover:bg-surface-2 hover:text-ink lg:hidden"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-3 py-3 no-scrollbar">
          {/* Search Trigger Box */}
          <button
            type="button"
            onClick={() => {
              onCloseMobile();
              onOpenSearch();
            }}
            className="mb-3 flex w-full items-center justify-between rounded-jk border border-edge bg-field px-3 py-2 text-left text-[13px] font-medium text-ink-3 shadow-jk-sm transition hover:border-edge-strong hover:text-ink"
          >
            <span className="flex items-center gap-2 truncate">
              <Search className="h-3.5 w-3.5 shrink-0 text-ink-3" />
              <span className="truncate">Search briefs...</span>
            </span>
            <span className="flex shrink-0 items-center gap-1">
              <kbd className="jk-kbd">Ctrl</kbd>
              <kbd className="jk-kbd">K</kbd>
            </span>
          </button>

          {/* Primary Nav */}
          <nav className="space-y-0.5">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive =
                activeSection === item.id &&
                selectedTopic === "all" &&
                activeSection !== "playbook";
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    onSelectSection(item.id);
                    onSelectTopic("all");
                    onCloseMobile();
                  }}
                  className={`flex w-full items-center justify-between rounded-jk px-3 py-2 text-[13.5px] font-semibold transition-all ${
                    isActive
                      ? "bg-ink text-paper shadow-jk-sm"
                      : "text-ink-2 hover:bg-surface-2/80 hover:text-ink"
                  }`}
                >
                  <span className="flex items-center gap-2.5">
                    <Icon className="h-4 w-4" />
                    {item.label}
                  </span>
                  {item.badge && (
                    <span
                      className={`rounded-full px-2 py-0.5 font-mono text-[10.5px] font-bold ${
                        isActive
                          ? "bg-jk-yellow text-[#141210]"
                          : "bg-surface-2 text-ink-2"
                      }`}
                    >
                      {item.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>

          {/* Goal-Based Curated Playbooks */}
          {playbooks.length > 0 && (
            <div className="mt-4 border-t border-edge pt-3.5">
              <div className="mb-1.5 flex items-center justify-between px-2">
                <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-ink-3">
                  <Layers className="h-3 w-3" />
                  Playbooks
                </span>
              </div>
              <div className="space-y-0.5">
                {playbooks.map((pb) => {
                  const active = activeSection === "playbook" && selectedPlaybookId === pb.id;
                  return (
                    <button
                      key={pb.id}
                      type="button"
                      onClick={() => {
                        onSelectPlaybook(pb.id);
                        onCloseMobile();
                      }}
                      className={`group flex w-full items-center justify-between rounded-jk px-2 py-1.5 text-left transition-all ${
                        active
                          ? "bg-ink text-paper shadow-jk-sm"
                          : "text-ink-2 hover:bg-surface-2/80 hover:text-ink"
                      }`}
                    >
                      <span className="flex min-w-0 items-center gap-2">
                        <span
                          className="h-2.5 w-2.5 shrink-0 rounded-[3px] border border-[#141210]/15"
                          style={{ backgroundColor: pb.accent_color }}
                        />
                        <span className="truncate text-[12.5px] font-semibold">{pb.title}</span>
                      </span>
                      <span
                        className={`ml-1.5 shrink-0 font-mono text-[10.5px] ${
                          active ? "text-paper/80" : "text-ink-4"
                        }`}
                      >
                        {pb.items.length}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Topics Section */}
          <div className="mt-4 border-t border-edge pt-3.5">
            <div className="mb-2 flex items-center justify-between px-2">
              <span className="text-[11px] font-semibold text-ink-3">Topics</span>
              {selectedTopic !== "all" && (
                <button
                  type="button"
                  onClick={() => onSelectTopic("all")}
                  className="text-[11px] font-semibold text-accent hover:underline"
                >
                  Reset
                </button>
              )}
            </div>

            <div className="space-y-0.5">
              {TOPICS.map((topic) => {
                const Icon = TOPIC_ICONS[topic.id];
                const isSelected = selectedTopic === topic.id && activeSection === "feed";
                const count = topicCounts[topic.id] ?? 0;
                const calibratedLvl = profile?.topic_depths?.[topic.id];

                return (
                  <button
                    key={topic.id}
                    type="button"
                    onClick={() => {
                      onSelectSection("feed");
                      onSelectTopic(isSelected ? "all" : topic.id);
                      onCloseMobile();
                    }}
                    className={`group flex w-full items-center justify-between rounded-jk px-2 py-1.5 text-left transition-all ${
                      isSelected
                        ? "bg-ink text-paper shadow-jk-sm"
                        : "text-ink-2 hover:bg-surface-2/80 hover:text-ink"
                    }`}
                  >
                    <span className="flex min-w-0 items-center gap-2.5">
                      <span
                        className="flex h-[24px] w-[24px] shrink-0 items-center justify-center rounded-[6px] text-[#141210] shadow-jk-sm"
                        style={{ backgroundColor: topic.pastelBg }}
                      >
                        <Icon className="h-3.5 w-3.5 stroke-[2.2]" />
                      </span>
                      <span className="truncate text-[12.5px] font-semibold">{topic.label}</span>
                    </span>
                    <span className="ml-2 flex shrink-0 items-center gap-1">
                      {calibratedLvl && (
                        <span
                          className={`rounded px-1 py-0.5 font-mono text-[9.5px] font-bold ${
                            isSelected ? "bg-paper/20 text-paper" : "bg-surface-2 text-ink-3"
                          }`}
                        >
                          L{calibratedLvl}
                        </span>
                      )}
                      <span
                        className={`font-mono text-[11px] ${
                          isSelected ? "text-paper/80" : "text-ink-4"
                        }`}
                      >
                        {count}
                      </span>
                      <ChevronRight
                        className={`h-3 w-3 ${
                          isSelected ? "text-paper/70" : "text-ink-4 group-hover:text-ink-2"
                        }`}
                      />
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Sticky Yellow CTA */}
      <div className="shrink-0 border-t border-edge p-3">
        <button
          type="button"
          onClick={() => {
            onCloseMobile();
            onOpenPreferences();
          }}
          className="flex w-full items-center justify-center gap-2 rounded-jk border border-[#141210]/15 bg-jk-yellow px-3 py-2 text-[12.5px] font-bold text-[#141210] shadow-jk-sm transition hover:brightness-95"
        >
          <SlidersHorizontal className="h-3.5 w-3.5 stroke-[2.3]" />
          Customize Feed
        </button>

        <div className="mt-2 flex items-center justify-between px-1 text-[11px] font-medium text-ink-3">
          <span>
            Depth:{" "}
            <strong className="font-semibold text-ink-2">
              {profile ? DEPTH_LABELS[profile.depth_level] : "Practitioner"}
            </strong>
          </span>
          <span className="font-mono text-[10.5px] text-ink-4">60/25/15</span>
        </div>
      </div>
    </div>
  );

  return (
    <>
      {!collapsed && (
        <aside className="hidden w-[256px] shrink-0 border-r border-edge bg-paper-2 lg:fixed lg:inset-y-0 lg:left-0 lg:z-30 lg:block">
          {innerContent}
        </aside>
      )}

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/35 backdrop-blur-[2px]"
            onClick={onCloseMobile}
          />
          <aside className="relative z-10 w-[276px] max-w-[85vw] border-r border-edge bg-paper-2 shadow-jk-xl">
            {innerContent}
          </aside>
        </div>
      )}
    </>
  );
}
