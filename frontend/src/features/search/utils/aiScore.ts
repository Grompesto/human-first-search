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