import type { SearchResult } from "@/features/search/types/search";
import SearchResultCard from "./SearchResultCard";
import EmptySearchResults from "./EmptySearchResults";
import SearchLoadingState from "./SearchLoadingState";

type SearchResultsProps = {
    results: SearchResult[];
    status: "idle" | "loading" | "success";
}

export default function SearchResults({ results, status }: SearchResultsProps) {
    if (status === "idle") {
        return null;
    }
    else if (status === "loading") {
        return <SearchLoadingState />;
    }
    else if (status === "success" && results.length === 0) {
        return <EmptySearchResults />;
    }
    return (
        <div className="flex flex-col gap-4 w-full">
            {results.map(result => (
                <SearchResultCard key={result.id} result={result} />
            ))}
        </div>
    );
}