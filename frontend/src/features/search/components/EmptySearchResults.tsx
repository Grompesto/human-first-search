import { Sprout } from "lucide-react";

export default function EmptySearchResults() {
    return (
        <div className="flex flex-col items-center text-center gap-3 rounded-2xl p-8 bg-muted">
            <Sprout className="w-12 h-12 text-sage" aria-hidden="true" />
            <h2 className="text-2xl font-semibold text-olive">Nothing has sprouted yet</h2>
            <p className="text-muted-foreground text-sm">
                We couldn&apos;t find any results for your search. Try different keywords or adjust your query.
            </p>
        </div>
    );
}
