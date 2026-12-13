export function getSignalLevel(score: number | null) {
        if (score === null) {
            return "unknown";
        } else if (score <= 30) {
            return "low";
        } else if (score <= 70) {
            return "medium";
        } else {
            return "high";
        }
    }

// Known estimates sort numerically; unknown is never coerced to a zero AI score.
export function compareAIScores(left: number | null, right: number | null) {
    if (left === null) return right === null ? 0 : 1;
    if (right === null) return -1;
    return left - right;
}
