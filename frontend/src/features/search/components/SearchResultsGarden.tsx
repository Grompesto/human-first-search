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
        <div className="flex flex-col items-center gap-5 w-full">
            {results.map((result) => (
                <div key={result.id} className="w-full max-w-3xl">
                    <SearchResultCard
                        result={result}
                        isSaved={savedIds.has(result.id)}
                        onToggleSave={onToggleSave}
                    />
                </div>
            ))}
        </div>
    );
}