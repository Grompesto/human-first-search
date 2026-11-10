import { LoaderCircle } from "lucide-react";

export default function SearchLoadingState() {
    
    return (
        <div role="status"
        aria-live="polite"
        className="flex flex-col items-center gap-3">
            <LoaderCircle className="animate-spin text-sage w-8 h-8" />
            <h2 className="text-lg font-semibold text-olive">Searching the garden...</h2>
            <p className="text-sm text-muted-foreground text-center">Looking for relevant pages and passages.</p>
        </div>
    );
}