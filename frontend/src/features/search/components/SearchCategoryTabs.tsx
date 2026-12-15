'use client';

import {
    Compass,
    FileText,
    Image as ImageIcon,
    PlaySquare,
    MessageSquareText,
} from "lucide-react";
import { useTranslation } from "react-i18next";
import type { ComponentType } from "react";

export type SearchCategory =
    | "all"
    | "articles"
    | "images"
    | "videos"
    | "discussions";

type SearchCategoryTabsProps = {
    activeCategory: SearchCategory;
    onCategoryChange: (category: SearchCategory) => void;
};

const CATEGORIES: {
    id: SearchCategory;
    translationKey: string;
    icon: ComponentType<{ className?: string }>;
}[] = [
    { id: "all", translationKey: "categoryAll", icon: Compass },
    { id: "articles", translationKey: "categoryArticles", icon: FileText },
    { id: "images", translationKey: "categoryImages", icon: ImageIcon },
    { id: "videos", translationKey: "categoryVideos", icon: PlaySquare },
    { id: "discussions", translationKey: "categoryDiscussions", icon: MessageSquareText },
];

export default function SearchCategoryTabs({
    activeCategory,
    onCategoryChange,
}: SearchCategoryTabsProps) {
    const { t } = useTranslation("search");

    return (
        <nav
            aria-label={t("categoriesLabel")}
            className="flex items-center gap-1 sm:gap-2 pt-1 overflow-x-auto w-full"
        >
            {CATEGORIES.map(({ id, translationKey, icon: Icon }) => {
                const isActive = activeCategory === id;

                return (
                    <button
                        key={id}
                        type="button"
                        onClick={() => onCategoryChange(id)}
                        aria-pressed={isActive}
                        className={`
                            relative flex items-center gap-1.5 px-3 py-2 text-sm font-medium rounded-xl
                            transition-all duration-200 shrink-0
                            ${
                                isActive
                                    ? "text-olive bg-[#82966A]/15"
                                    : "text-muted-foreground hover:text-olive hover:bg-[#82966A]/10"
                            }
                        `}
                    >
                        <Icon
                            className={`w-4 h-4 ${
                                isActive ? "text-primary" : "text-sage"
                            }`}
                        />

                        <span>{t(translationKey)}</span>

                        {isActive && (
                            <span className="absolute bottom-0 left-3 right-3 h-0.5 rounded-full bg-primary" />
                        )}
                    </button>
                );
            })}
        </nav>
    );
}