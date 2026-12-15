'use client';

import type { SearchResult } from "@/features/search/types/search";
import AIPresenceIndicator from "./AIPresenceIndicator";
import { Button } from "@/components/ui/button";
import { Plus, Check, ExternalLink } from "lucide-react";
import { useTranslation } from "react-i18next";

type SearchResultProps = {
    result: SearchResult;
    isSaved?: boolean;
    onToggleSave?: (result: SearchResult) => void;
};

export default function SearchResultCard({
    result,
    isSaved = false,
    onToggleSave,
}: SearchResultProps) {
    const { t } = useTranslation("search");

    return (
        <div className="
            bg-card/95 backdrop-blur-sm
            border border-[#82966A]/30
            rounded-tl-3xl rounded-br-3xl rounded-tr-lg rounded-bl-lg
            p-5
            shadow-sm shadow-[#82966A]/10
            w-full flex flex-col gap-3
            transition-all duration-300
            hover:shadow-md hover:border-[#82966A]/60 hover:-translate-y-0.5
        ">
            <div className="flex items-start justify-between gap-3">
                <a
                    href={result.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="group flex items-center gap-1.5 min-w-0"
                >
                    <h2 className="text-olive text-lg font-semibold leading-snug group-hover:underline truncate">
                        {result.title}
                    </h2>

                    <ExternalLink className="w-4 h-4 shrink-0 text-sage opacity-0 group-hover:opacity-100 transition-opacity" />
                </a>

                {onToggleSave && (
                    <Button
                        type="button"
                        size="sm"
                        variant={isSaved ? "secondary" : "outline"}
                        onClick={() => onToggleSave(result)}
                        aria-label={
                            isSaved
                                ? t("harvested")
                                : t("harvest")
                        }
                        className={`
                            rounded-xl shrink-0 gap-1.5 text-xs transition-all
                            ${isSaved
                                ? "bg-[#82966A]/20 text-olive border-[#82966A]/40 hover:bg-[#82966A]/30"
                                : "border-[#82966A]/30 hover:bg-[#82966A]/10 text-foreground"
                            }
                        `}
                    >
                        {isSaved ? (
                            <>
                                <Check className="w-3.5 h-3.5 text-sage" />
                                <span>{t("harvested")}</span>
                            </>
                        ) : (
                            <>
                                <Plus className="w-3.5 h-3.5 text-sage" />
                                <span>{t("harvest")}</span>
                            </>
                        )}
                    </Button>
                )}
            </div>

            <a
                className="text-sage text-sm hover:underline truncate"
                href={result.url}
                target="_blank"
                rel="noopener noreferrer"
            >
                {result.url}
            </a>

            <p className="text-foreground text-sm leading-relaxed">
                {result.snippet}
            </p>

            <AIPresenceIndicator aiScore={result.ai_score} />
        </div>
    );
}