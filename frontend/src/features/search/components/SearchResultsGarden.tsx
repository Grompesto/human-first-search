"use client";

import { useEffect, useRef, useState } from "react";
import SearchResultCard from "./SearchResultCard";
import type { SearchResult } from "@/features/search/types/search";
import RootConnections from "./RootConnections";

type SearchResultsGardenProps = {
    results: SearchResult[];
}

export type CardPosition = {
    id: string;
    x: number;
    y: number;
    isEven: boolean;
};

export default function SearchResultsGarden({ results }: SearchResultsGardenProps) {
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
        <div ref={containerRef} className="relative min-h-[500px]">
            <div className="absolute inset-0 z-0 pointer-events-none">
                <RootConnections positions={cardPositions} />
            </div>
            
            <div className="relative z-10 grid grid-cols-1 md:grid-cols-2 gap-x-50 gap-y-50">
                {results.map((result, index) => (
                    <div 
                        key={result.id}
                        ref={(el) => { cardRefs.current[result.id] = el; }}
                        className="[&:nth-child(even)]:md:translate-y-6"
                    >
                        <SearchResultCard result={result} />
                    </div>
                ))}
            </div>
        </div>
    );
}