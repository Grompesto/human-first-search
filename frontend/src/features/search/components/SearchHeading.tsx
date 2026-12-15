'use client';

import { Sprout } from "lucide-react";
import { useTranslation } from "react-i18next";

type SearchHeadingProps = {
    title: string;
    subtitle?: string;
    compact?: boolean;
    onClick?: () => void;
};

export default function SearchHeading({
    title,
    subtitle,
    compact = false,
    onClick,
}: SearchHeadingProps) {
    const { t } = useTranslation("search");

    return (
        <div
            onClick={onClick}
            className={`
                flex flex-col gap-1 transition-all
                ${compact ? "items-start text-left cursor-pointer group" : "items-center text-center"}
            `}
            title={compact ? t("returnToHomeSearch") : undefined}
        >
            <div className="flex items-center gap-2">
                <h1 className={`font-bold tracking-tight text-olive leading-none ${compact ? "text-2xl group-hover:opacity-80 transition-opacity" : "text-4xl"}`}>
                    {title}
                </h1>

                <Sprout
                    className={`text-sage ${compact ? "h-6 w-6" : "h-8 w-8"}`}
                    aria-hidden="true"
                />
            </div>

            {!compact && subtitle && (
                <p className="text-base text-muted-foreground">
                    {subtitle}
                </p>
            )}
        </div>
    );
}