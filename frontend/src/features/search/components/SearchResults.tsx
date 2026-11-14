import type { SearchResult } from "@/features/search/types/search";
import SearchResultCard from "./SearchResultCard";
import EmptySearchResults from "./EmptySearchResults";
import SearchLoadingState from "./SearchLoadingState";
import SearchErrorState from "./SearchErrorState";

type SearchResultsProps = {
    results: SearchResult[];
    onRetry: () => void;
    status: "idle" | "loading" | "success" | "error";
}

export default function SearchResults({ results, status, onRetry }: SearchResultsProps) {
    if (status === "idle") {
        return null;
    }
    else if (status === "loading") {
        return <SearchLoadingState />;
    }
    else if (status === "success" && results.length === 0) {
        return <EmptySearchResults />;
    }
    else if (status === "error") {
        return <SearchErrorState onRetry={onRetry} />;
    }
    return (
        <div className="flex flex-col gap-4 w-full">
            {results.map(result => (
                <SearchResultCard key={result.id} result={result} />
            ))}
        </div>
    );
}