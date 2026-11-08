import type { SearchResult } from "@/features/search/types/search";
import AIPresenceIndicator from "./AIPresenceIndicator";

type SearchResultProps = {
    result: SearchResult;
}

export default function SearchResultCard({ result }: SearchResultProps) {
    return (
        <div className="bg-card border border-border rounded-2xl p-5 shadow-sm w-full flex flex-col gap-3">
            <h2 className="text-olive text-lg font-semibold leading-snug">{result.title}</h2>
            <a className="text-sage text-sm hover:underline"
            href={result.url}>{result.url}</a>
            <p className="text-foreground text-sm leading-relaxed">{result.excerpt}</p>
            <AIPresenceIndicator aiScore={result.aiScore} />
        </div>
    );
}
