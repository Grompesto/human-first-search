'use client';

import { Compass, FileText, Image as ImageIcon, PlaySquare, MessageSquareText } from "lucide-react";

export type SearchCategory = "all" | "articles" | "images" | "videos" | "discussions";

type SearchCategoryTabsProps = {
    activeCategory: SearchCategory;
    onCategoryChange: (category: SearchCategory) => void;
};

const CATEGORIES: { id: SearchCategory; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
    { id: "all", label: "All", icon: Compass },
    { id: "articles", label: "Articles", icon: FileText },
    { id: "images", label: "Images", icon: ImageIcon },
    { id: "videos", label: "Videos", icon: PlaySquare },
    { id: "discussions", label: "Discussions", icon: MessageSquareText },
];

export default function SearchCategoryTabs({ activeCategory, onCategoryChange }: SearchCategoryTabsProps) {
    return (
        <nav aria-label="Search categories" className="flex items-center gap-1 sm:gap-2 pt-1 overflow-x-auto w-full">
            {CATEGORIES.map(({ id, label, icon: Icon }) => {
                const isActive = activeCategory === id;
                return (
                    <button
                        key={id}
                        type="button"
                        onClick={() => onCategoryChange(id)}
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
                        <Icon className={`w-4 h-4 ${isActive ? "text-primary" : "text-sage"}`} />
                        <span>{label}</span>
                        {isActive && (
                            <span className="absolute bottom-0 left-3 right-3 h-0.5 rounded-full bg-primary" />
                        )}
                    </button>
                );
            })}
        </nav>
    );
}