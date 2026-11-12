import { getSignalLevel } from "@/features/search/utils/aiScore";

type AIPresenceIndicatorProps = {
    aiScore: number | null;
}
    
export default function AIPresenceIndicator({ aiScore }: AIPresenceIndicatorProps) {
    const signalLevel = getSignalLevel(aiScore);
    const signalColors = {
    low: "text-sage bg-sage/10",
    medium: "text-olive bg-olive/10",
    high: "text-primary bg-primary/10",
    unknown: "text-muted-foreground bg-muted"
    } as const;

    return (
        <div className="bg-secondary rounded-xl px-3 py-2 text-sm flex items-center justify-between flex-wrap gap-2">
            <p className={`${signalColors[signalLevel]} px-2 py-1 rounded-full inline-flex font-medium`}>
                    AI signal: {aiScore !== null ? `${aiScore}/100` : "Unknown"}
            </p>
            <p className="text-xs text-muted-foreground">Experimental estimate.</p>
        </div>
    );
}