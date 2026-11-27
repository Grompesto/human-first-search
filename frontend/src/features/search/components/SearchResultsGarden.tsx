'use client';

import { useRef, useState, useEffect } from "react";
import SearchResultCard from "./SearchResultCard";
import type { SearchResult } from "@/features/search/types/search";
import RootConnections from "./RootConnections";

type SearchResultsGardenProps = {
    results: SearchResult[];
    savedIds: Set<string>;
    onToggleSave: (result: SearchResult) => void;
};

export type CardPosition = {
    id: string;
    x: number;
    y: number;
    isEven: boolean;
};

export default function SearchResultsGarden({ results, savedIds, onToggleSave }: SearchResultsGardenProps) {
    const containerRef = useRef<HTMLDivElement>(null);
    const [cardPositions, setCardPositions] = useState<CardPosition[]>([]);
    
    const cardRefs = useRef<{ [key: string]: HTMLDivElement | null }>({});

    useEffect(() => {
        if (!containerRef.current) return;

        const containerRect = containerRef.current.getBoundingClientRect();
        const positions: CardPosition[] = [];

        results.forEach((result, index) => {
            const cardEl = cardRefs.current[result.id];
            if (cardEl) {
                const rect = cardEl.getBoundingClientRect();
                positions.push({
                    id: result.id,
                    x: rect.left - containerRect.left,
                    y: rect.top - containerRect.top + rect.height / 2, 
                    isEven: index % 2 !== 0,
                });
            }
        });

        setCardPositions(positions);
    }, [results]);

    return (
        <div ref={containerRef} className="relative min-h-[500px] w-full">
            {/* Слой с SVG-ветвями */}
            <div className="absolute inset-0 z-0 pointer-events-none">
                <RootConnections positions={cardPositions} />
            </div>
            
            {/* Выдача выровнена строго по левому краю на уровне searchbar */}
            <div className="relative z-10 flex flex-col gap-5 w-full">
                {results.map((result) => (
                    <div 
                        key={result.id}
                        ref={(el) => { cardRefs.current[result.id] = el; }}
                        className="w-full"
                    >
                        <SearchResultCard 
                            result={result} 
                            isSaved={savedIds.has(result.id)}
                            onToggleSave={onToggleSave}
                        />
                    </div>
                ))}
            </div>
        </div>
    );
}