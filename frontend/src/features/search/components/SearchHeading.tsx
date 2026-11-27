import { Sprout } from "lucide-react";

type SearchHeadingProps = {
    title: string;
    subtitle?: string;
    compact?: boolean;
};

export default function SearchHeading({ title, subtitle, compact = false }: SearchHeadingProps) {
    return (
        <div className={`flex flex-col gap-1 ${compact ? "items-start text-left" : "items-center text-center"}`}>
            <div className="flex items-center gap-2">
                <h1 className={`font-bold tracking-tight text-olive leading-none ${compact ? "text-2xl" : "text-4xl"}`}>
                    {title}
                </h1>
                <Sprout className={`text-sage ${compact ? "h-6 w-6" : "h-8 w-8"}`} aria-hidden="true" />
            </div>
            {!compact && subtitle && (
                <p className="text-base text-muted-foreground">{subtitle}</p>
            )}
        </div>
    );
}