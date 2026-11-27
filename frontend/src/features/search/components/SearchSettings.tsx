'use client';

import { Slider } from "@/components/ui/slider";
import { Button } from "@/components/ui/button";
import { Bot, Brain, SlidersHorizontal, RotateCcw } from "lucide-react";

export type SortOption = "best_match" | "human_first" | "keyword_match";
export type SourceFilter = "all" | "wikipedia" | "other";

interface SearchSettingsProps {
    strictness: number;
    onStrictnessChange: (value: number) => void;
    sortBy: SortOption;
    onSortByChange: (value: SortOption) => void;
    sourceFilter: SourceFilter;
    onSourceFilterChange: (value: SourceFilter) => void;
}

export default function SearchSettings({
    strictness,
    onStrictnessChange,
    sortBy,
    onSortByChange,
    sourceFilter,
    onSourceFilterChange,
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

    return (
        <div className="
            flex flex-col gap-4
            bg-card/95 backdrop-blur-sm 
            border border-[#82966A]/30 
            rounded-3xl 
            p-5 
            shadow-sm shadow-[#82966A]/10 
            w-full 
            transition-all duration-300
        ">
            {/* Шапка панели фильтров */}
            <div className="flex items-center justify-between border-b border-[#82966A]/15 pb-2.5">
                <div className="flex items-center gap-2">
                    <SlidersHorizontal className="w-4 h-4 text-sage" />
                    <h2 className="text-olive text-base font-semibold">Garden Filters</h2>
                </div>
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

            {/* Сетка внутри панели: слева AI-слайдер, справа понятная сортировка и источник */}
            <div className="grid grid-cols-1 md:grid-cols-12 gap-5 items-center">
                {/* Левая часть (6 колонок): AI Strictness */}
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
                        value={[strictness ?? 0]}
                        onValueChange={handleValueChange}
                        min={0}
                        max={100}
                        step={1}
                        aria-label="AI Strictness"
                        className="w-full py-1"
                    />
                </div>

                {/* Правая часть (6 колонок): Сортировка и Источник */}
                <div className="md:col-span-6 flex flex-col gap-3 md:border-l md:border-[#82966A]/15 md:pl-5">
                    {/* Сортировка */}
                    <div className="flex flex-col gap-1.5">
                        <label className="text-xs font-medium text-olive">Sort By</label>
                        <div className="flex flex-wrap gap-1.5">
                            {[
                                { id: "best_match", label: "Best Match" },
                                { id: "human_first", label: "Human-First" },
                                { id: "keyword_match", label: "Keyword Match" },
                            ].map((opt) => (
                                <button
                                    key={opt.id}
                                    type="button"
                                    onClick={() => onSortByChange(opt.id as SortOption)}
                                    className={`px-2.5 py-1 rounded-lg text-xs font-medium transition-all ${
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

                    {/* Источник на всю ширину */}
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
    );
}