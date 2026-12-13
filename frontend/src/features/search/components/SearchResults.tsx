import type { SearchResult } from "@/features/search/types/search";
import SearchResultsGarden from "./SearchResultsGarden";
import EmptySearchResults from "./EmptySearchResults";
import SearchLoadingState from "./SearchLoadingState";
import SearchErrorState from "./SearchErrorState";

type SearchResultsProps = {
    results: SearchResult[];
    onRetry: () => void;
    status: "idle" | "loading" | "success" | "error";
    savedIds: Set<string>;
    onToggleSave: (result: SearchResult) => void;
}

export default function SearchResults({ results, status, onRetry, savedIds, onToggleSave }: SearchResultsProps) {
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
        <SearchResultsGarden 
            results={results} 
            savedIds={savedIds} 
            onToggleSave={onToggleSave} 
        />
    );
}