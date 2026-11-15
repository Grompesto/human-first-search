import type { SearchResult } from "@/features/search/types/search";
import AIPresenceIndicator from "./AIPresenceIndicator";

type SearchResultProps = {
    result: SearchResult;
}

export default function SearchResultCard({ result }: SearchResultProps) {
    return (
        <div className="
            bg-card/95 backdrop-blur-sm 
            border border-[#82966A]/30 
            rounded-tl-3xl rounded-br-3xl rounded-tr-lg rounded-bl-lg 
            p-5 
            shadow-sm shadow-[#82966A]/10 
            w-full flex flex-col gap-3 
            transition-all duration-300 
            hover:shadow-md hover:border-[#82966A]/60 hover:-translate-y-0.5
        ">
            <h2 className="text-olive text-lg font-semibold leading-snug">{result.title}</h2>
            <a 
                className="text-sage text-sm hover:underline truncate"
                href={result.url}
                target="_blank"
                rel="noopener noreferrer"
            >
                {result.url}
            </a>
            <p className="text-foreground text-sm leading-relaxed">{result.excerpt}</p>
            <AIPresenceIndicator aiScore={result.aiScore} />
        </div>
    );
}