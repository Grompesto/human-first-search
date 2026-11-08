import type { SearchResult } from "@/features/search/types/search";
import SearchResultCard from "./SearchResultCard";

type SearchResultsProps = {
    results: SearchResult[];
}

export default function SearchResults({ results }: SearchResultsProps) {
    return (
        <div className="flex flex-col gap-4 w-full">
            {results.map(result => (
                <SearchResultCard key={result.id} result={result} />
            ))}
        </div>
    );
}