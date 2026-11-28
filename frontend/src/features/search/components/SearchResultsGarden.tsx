'use client';

import SearchResultCard from "./SearchResultCard";
import type { SearchResult } from "@/features/search/types/search";

type SearchResultsGardenProps = {
    results: SearchResult[];
    savedIds: Set<string>;
    onToggleSave: (result: SearchResult) => void;
};

export default function SearchResultsGarden({
    results,
    savedIds,
    onToggleSave,
}: SearchResultsGardenProps) {
    return (
        <div className="flex flex-col gap-5 w-full">
            {results.map((result) => (
                <SearchResultCard
                    key={result.id}
                    result={result}
                    isSaved={savedIds.has(result.id)}
                    onToggleSave={onToggleSave}
                />
            ))}
        </div>
    );
}