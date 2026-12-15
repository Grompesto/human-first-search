'use client';

import type { SearchResult } from "@/features/search/types/search";
import { Button } from "@/components/ui/button";
import {
    Sprout,
    Trash2,
    Copy,
    Check,
    ExternalLink,
} from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

type GardenBasketProps = {
    savedResults: SearchResult[];
    onRemove: (id: string) => void;
    onClear: () => void;
};

export default function GardenBasket({
    savedResults,
    onRemove,
    onClear,
}: GardenBasketProps) {
    const [copied, setCopied] = useState(false);
    const { t } = useTranslation("search");

    function handleCopyMarkdown() {
        if (savedResults.length === 0) return;

        const markdown = savedResults
            .map(
                (item, idx) =>
                    `${idx + 1}. [${item.title}](${item.url})\n   > ${item.snippet}`
            )
            .join("\n\n");

        navigator.clipboard.writeText(markdown);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    }

    return (
        <aside
            className="
                bg-card/95 backdrop-blur-sm
                border border-[#82966A]/30
                rounded-3xl
                p-6
                shadow-sm shadow-[#82966A]/10
                flex flex-col gap-4
                sticky top-6
                transition-all duration-300
            "
        >
            <div className="flex items-center justify-between border-b border-[#82966A]/20 pb-3">
                <div className="flex items-center gap-2">
                    <Sprout className="w-5 h-5 text-sage" />

                    <h2 className="text-olive text-lg font-semibold">
                        {t("basketTitle")}
                    </h2>

                    <span className="text-xs font-medium bg-[#82966A]/15 text-olive px-2.5 py-0.5 rounded-full">
                        {savedResults.length}
                    </span>
                </div>

                {savedResults.length > 0 && (
                    <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        onClick={onClear}
                        className="text-xs text-muted-foreground hover:text-destructive h-8 px-2"
                    >
                        {t("clearAll")}
                    </Button>
                )}
            </div>

            {savedResults.length === 0 ? (
                <div className="py-10 px-4 text-center flex flex-col items-center gap-2 border border-dashed border-[#82966A]/30 rounded-2xl bg-background/40">
                    <p className="text-sm font-medium text-olive">
                        {t("basketEmpty")}
                    </p>

                    <p className="text-xs text-muted-foreground max-w-xs leading-relaxed">
                        {t("basketEmptyDescription", {
                            harvest: `+ ${t("harvest")}`,
                        })}
                    </p>
                </div>
            ) : (
                <>
                    <div className="flex flex-col gap-3 max-h-[55vh] overflow-y-auto pr-1">
                        {savedResults.map((item) => (
                            <div
                                key={item.id}
                                className="
                                    group flex items-start justify-between gap-3
                                    p-3.5 rounded-2xl
                                    bg-background/70 border border-[#82966A]/20
                                    hover:border-[#82966A]/50 transition-all
                                "
                            >
                                <div className="flex flex-col gap-1 min-w-0">
                                    <a
                                        href={item.url}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        className="text-sm font-semibold text-olive hover:underline flex items-center gap-1.5 truncate"
                                    >
                                        <span className="truncate">
                                            {item.title}
                                        </span>

                                        <ExternalLink className="w-3.5 h-3.5 shrink-0 text-sage" />
                                    </a>

                                    <p className="text-xs text-muted-foreground line-clamp-2 leading-relaxed">
                                        {item.snippet}
                                    </p>
                                </div>

                                <button
                                    type="button"
                                    onClick={() => onRemove(item.id)}
                                    aria-label={t("removeSavedResult", {
                                        title: item.title,
                                    })}
                                    className="text-muted-foreground hover:text-destructive p-1 rounded-lg transition-colors shrink-0"
                                >
                                    <Trash2 className="w-4 h-4" />
                                </button>
                            </div>
                        ))}
                    </div>

                    <Button
                        type="button"
                        onClick={handleCopyMarkdown}
                        className="
                            w-full mt-1 rounded-xl
                            bg-primary hover:bg-primary/90
                            text-primary-foreground
                            flex items-center justify-center gap-2
                        "
                    >
                        {copied ? (
                            <>
                                <Check className="w-4 h-4" />
                                <span>{t("copiedAsMarkdown")}</span>
                            </>
                        ) : (
                            <>
                                <Copy className="w-4 h-4" />
                                <span>{t("exportBasket")}</span>
                            </>
                        )}
                    </Button>
                </>
            )}
        </aside>
    );
}