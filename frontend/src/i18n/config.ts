export const DEFAULT_LANGUAGE = "en" as const;

export const LANGUAGE_STORAGE_KEY = "garden-language";

export const PREFERENCES_STORAGE_KEY = "garden-preferences";

export const SUPPORTED_LANGUAGES = [
    "en",
    "pl",
    "uk",
] as const;

export type Language =
    (typeof SUPPORTED_LANGUAGES)[number];