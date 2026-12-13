'use client';

import { Slider } from "@/components/ui/slider";
import { Button } from "@/components/ui/button";
import { Bot, Brain, SlidersHorizontal, RotateCcw, ChevronUp, ChevronDown } from "lucide-react";

export type SortOption = "best_match" | "human_first" | "keyword_match";
export type SourceFilter = "all" | "wikipedia" | "other";

interface SearchSettingsProps {
    strictness: number;
    onStrictnessChange: (value: number) => void;
    sortBy: SortOption;
    onSortByChange: (value: SortOption) => void;
    sourceFilter: SourceFilter;
    onSourceFilterChange: (value: SourceFilter) => void;
    isCollapsed?: boolean;
    onToggleCollapse?: () => void;
}

export default function SearchSettings({
    strictness,
    onStrictnessChange,
    sortBy,
    onSortByChange,
    sourceFilter,
    onSourceFilterChange,
    isCollapsed = false,
    onToggleCollapse,
}: SearchSettingsProps) {
    function handleValueChange(value: number | readonly number[]) {
        const numericValue = Array.isArray(value) ? value[0] : value;
        onStrictnessChange(isNaN(numericValue) ? 0 : numericValue);
    }

    function handleReset() {
        onStrictnessChange(0);
        onSortByChange("best_match");
        onSourceFilterChange("all");
    }

    const hasActiveFilters =
        strictness !== 0 || sortBy !== "best_match" || sourceFilter !== "all";

    return (
        <div className="relative w-full pb-3.5">
            <div
                className="
                    flex flex-col
                    bg-card/95 backdrop-blur-sm
                    border border-[#82966A]/30
                    rounded-3xl
                    px-5 py-4
                    shadow-sm shadow-[#82966A]/10
                    w-full
                    transition-colors duration-300
                "
            >
                <div
                    className={`flex items-center justify-between transition-all duration-300 ${
                        isCollapsed ? "pb-0" : "border-b border-[#82966A]/15 pb-3 mb-4"
                    }`}
                >
                    <div className="flex items-center gap-2">
                        <SlidersHorizontal className="w-4 h-4 text-sage shrink-0" />
                        <h2 className="text-olive text-base font-semibold tracking-tight">
                            Garden Filters
                        </h2>
                    </div>

                    <div
                        className={`transition-all duration-200 ${
                            !isCollapsed && hasActiveFilters
                                ? "opacity-100 scale-100 pointer-events-auto"
                                : "opacity-0 scale-95 pointer-events-none"
                        }`}
                    >
                        <Button
                            type="button"
                            onClick={handleReset}
                            variant="ghost"
                            size="sm"
                            className="h-7 px-2 text-xs text-muted-foreground hover:text-olive gap-1"
                        >
                            <RotateCcw className="w-3 h-3" />
                            <span>Reset</span>
                        </Button>
                    </div>
                </div>

                <div
                    className={`grid transition-[grid-template-rows,opacity] duration-300 ease-in-out ${
                        isCollapsed
                            ? "grid-rows-[0fr] opacity-0 pointer-events-none"
                            : "grid-rows-[1fr] opacity-100 pointer-events-auto"
                    }`}
                >
                    <div className="overflow-hidden">
                        <div
                            className={`grid grid-cols-1 md:grid-cols-12 gap-5 items-center pb-1 transition-transform duration-300 ease-in-out ${
                                isCollapsed ? "-translate-y-2" : "translate-y-0"
                            }`}
                        >
                            <div className="md:col-span-6 flex flex-col gap-2.5">
                                <div className="flex items-center justify-between text-sm">
                                    <span className="font-medium text-olive">AI Strictness</span>
                                    <span className="font-semibold text-primary">{strictness}%</span>
                                </div>

                                <div className="flex items-center justify-between text-xs text-muted-foreground">
                                    <div className="flex items-center gap-1.5">
                                        <Bot className="text-sage w-4 h-4 shrink-0" />
                                        <span>Allow AI</span>
                                    </div>
                                    <div className="flex items-center gap-1.5">
                                        <span>Strict Human-Only</span>
                                        <Brain className="text-sage w-4 h-4 shrink-0" />
                                    </div>
                                </div>

                                <Slider
                                    disabled
                                    value={[strictness ?? 0]}
                                    onValueChange={handleValueChange}
                                    min={0}
                                    max={100}
                                    step={1}
                                    aria-label="AI Strictness"
                                    className="w-full py-1"
                                />
                                <p className="text-xs text-muted-foreground">
                                    AI filtering is unavailable. Authorship is shown as Unknown.
                                </p>
                            </div>

                            <div className="md:col-span-6 flex flex-col gap-3 md:border-l md:border-[#82966A]/15 md:pl-5">
                                <div className="flex flex-col gap-1.5">
                                    <label className="text-xs font-medium text-olive">Sort By</label>
                                    <div className="flex flex-wrap gap-1.5">
                                        {[
                                            { id: "best_match", label: "Best Match" },
                                            { id: "human_first", label: "Human-First" },
                                            { id: "keyword_match", label: "Relevance" },
                                        ].map((opt) => (
                                            <button
                                                key={opt.id}
                                                type="button"
                                                disabled={opt.id === "human_first"}
                                                title={opt.id === "human_first" ? "AI estimates are unavailable" : undefined}
                                                onClick={() => onSortByChange(opt.id as SortOption)}
                                                className={`px-2.5 py-1 rounded-lg text-xs font-medium transition-all disabled:opacity-40 ${
                                                    sortBy === opt.id
                                                        ? "bg-primary text-primary-foreground shadow-xs"
                                                        : "bg-background/70 text-foreground border border-[#82966A]/25 hover:bg-[#82966A]/10"
                                                }`}
                                            >
                                                {opt.label}
                                            </button>
                                        ))}
                                    </div>
                                </div>

                                <div className="flex flex-col gap-1.5">
                                    <label className="text-xs font-medium text-olive">Source Domain</label>
                                    <div className="flex gap-1.5">
                                        {[
                                            { id: "all", label: "All Sources" },
                                            { id: "wikipedia", label: "Wikipedia" },
                                            { id: "other", label: "Blogs & Docs" },
                                        ].map((src) => (
                                            <button
                                                key={src.id}
                                                type="button"
                                                onClick={() => onSourceFilterChange(src.id as SourceFilter)}
                                                className={`flex-1 py-1 px-2 rounded-lg text-xs font-medium transition-all ${
                                                    sourceFilter === src.id
                                                        ? "bg-[#82966A]/25 text-olive border border-[#82966A]/50 font-semibold"
                                                        : "bg-background/70 text-muted-foreground border border-[#82966A]/20 hover:bg-[#82966A]/10"
                                                }`}
                                            >
                                                {src.label}
                                            </button>
                                        ))}
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            {onToggleCollapse && (
                <button
                    type="button"
                    onClick={onToggleCollapse}
                    aria-expanded={!isCollapsed}
                    aria-label={isCollapsed ? "Expand filters" : "Collapse filters"}
                    className="
                        group
                        absolute bottom-0 left-1/2 -translate-x-1/2
                        flex items-center gap-1.5
                        px-4 py-1
                        rounded-b-2xl
                        bg-card/95 border-x border-b border-[#82966A]/35
                        text-[11px] font-medium text-olive/85
                        shadow-xs
                        hover:bg-[#82966A]/15 hover:text-olive hover:pb-1.5 hover:bottom-[-2px]
                        active:scale-[0.98]
                        transition-all duration-200 ease-out cursor-pointer
                    "
                >
                    <span className="w-5 h-1 rounded-full bg-[#82966A]/40 group-hover:bg-[#82966A]/70 transition-colors" />
                    <span>{isCollapsed ? "Show" : "Hide"}</span>
                    {isCollapsed ? (
                        <ChevronDown className="w-3.5 h-3.5 text-sage transition-transform duration-200 group-hover:translate-y-0.5" />
                    ) : (
                        <ChevronUp className="w-3.5 h-3.5 text-sage transition-transform duration-200 group-hover:-translate-y-0.5" />
                    )}
                </button>
            )}
        </div>
    );
}
