import { Sprout } from "lucide-react";

type SearchHeadingProps = {
    title: string;
    subtitle: string;
};

export default function SearchHeading({ title, subtitle }: SearchHeadingProps) {
    return (
        <div className="flex flex-col items-center gap-2 text-center">
            <div className="flex items-center gap-2 ">
                <h1 className="text-4xl font-bold tracking-tight text-olive leading-none">{title}</h1>
                <Sprout className="h-8 w-8 text-sage" aria-hidden="true" />
            </div>
            <p className="text-base text-muted-foreground">{subtitle}</p>
        </div>
    );
}