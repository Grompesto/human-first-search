import { CircleAlert } from "lucide-react";
import { Button } from "@/components/ui/button";

type SearchErrorStateProps = {
    onRetry: () => void;
}

export default function SearchErrorState({ onRetry }: SearchErrorStateProps) {
    return (
        <div className="flex flex-col items-center text-center gap-3 rounded-2xl p-8 bg-muted">
            <CircleAlert className="w-12 h-12 text-primary"/>
            <h2 className="text-2xl font-semibold text-olive">Something went wrong.</h2>
            <p className="text-muted-foreground text-sm">We couldn&apos;t complete your search. Please try again.</p>
            <Button 
            variant="outline"
            onClick={onRetry}>Try again</Button>
        </div>
    );
}
