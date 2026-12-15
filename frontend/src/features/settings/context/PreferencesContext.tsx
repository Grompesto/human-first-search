"use client";

import {
    createContext,
    useCallback,
    useContext,
    useEffect,
    useState,
    type ReactNode,
} from "react";

import { useTranslation } from "react-i18next";

import i18n from "@/i18n/i18n";

import {
    DEFAULT_LANGUAGE,
    LANGUAGE_STORAGE_KEY,
    PREFERENCES_STORAGE_KEY,
    SUPPORTED_LANGUAGES,
    type Language,
} from "@/i18n/config";

export type Theme = "system" | "light" | "dark";

export type TextSize = "small" | "normal" | "large";

export type SortPreference =
    | "best_match"
    | "human_first"
    | "keyword_match";

export type GardenPreferences = {
    language: Language;
    theme: Theme;
    textSize: TextSize;
    reduceMotion: boolean;
    defaultSorting: SortPreference;
};

const DEFAULT_PREFERENCES: GardenPreferences = {
    language: DEFAULT_LANGUAGE,
    theme: "system",
    textSize: "normal",
    reduceMotion: false,
    defaultSorting: "best_match",
};

type PreferencesContextType = {
    preferences: GardenPreferences;
    isLoaded: boolean;

    updatePreference: <K extends keyof GardenPreferences>(
        key: K,
        value: GardenPreferences[K]
    ) => void;

    setLanguage: (language: Language) => Promise<void>;
    savePreferences: () => void;
    resetPreferences: () => Promise<void>;

    t: ReturnType<typeof useTranslation>["t"];
};

const PreferencesContext =
    createContext<PreferencesContextType | null>(null);

type PreferencesProviderProps = {
    children: ReactNode;
};

function isSupportedLanguage(
    value: unknown
): value is Language {
    return (
        typeof value === "string" &&
        SUPPORTED_LANGUAGES.includes(value as Language)
    );
}

export function PreferencesProvider({
    children,
}: PreferencesProviderProps) {
    const [preferences, setPreferences] =
        useState<GardenPreferences>(DEFAULT_PREFERENCES);

    const [isLoaded, setIsLoaded] = useState(false);

    const { t } = useTranslation();

    useEffect(() => {
        let cancelled = false;

        async function loadPreferences() {
            try {
                const stored = localStorage.getItem(
                    PREFERENCES_STORAGE_KEY
                );

                const storedLanguage = localStorage.getItem(
                    LANGUAGE_STORAGE_KEY
                );

                const parsed = stored
                    ? JSON.parse(stored) as Partial<GardenPreferences>
                    : {};

                const language = isSupportedLanguage(storedLanguage)
                    ? storedLanguage
                    : isSupportedLanguage(parsed.language)
                        ? parsed.language
                        : DEFAULT_LANGUAGE;

                const loadedPreferences: GardenPreferences = {
                    ...DEFAULT_PREFERENCES,
                    ...parsed,
                    language,
                };

                await i18n.changeLanguage(language);

                if (cancelled) return;

                setPreferences(loadedPreferences);

                document.documentElement.lang = language;

            } catch (error) {
                console.error(
                    "Could not load preferences:",
                    error
                );

                if (cancelled) return;

                await i18n.changeLanguage(DEFAULT_LANGUAGE);

                setPreferences(DEFAULT_PREFERENCES);

                document.documentElement.lang = DEFAULT_LANGUAGE;

            } finally {
                if (!cancelled) {
                    setIsLoaded(true);
                }
            }
        }

        void loadPreferences();

        return () => {
            cancelled = true;
        };
    }, []);

    useEffect(() => {
        if (!isLoaded) return;

        const root = document.documentElement;

        const prefersDark = window.matchMedia(
            "(prefers-color-scheme: dark)"
        ).matches;

        const shouldUseDark =
            preferences.theme === "dark" ||
            (
                preferences.theme === "system" &&
                prefersDark
            );

        root.classList.toggle("dark", shouldUseDark);

        root.dataset.textSize = preferences.textSize;

        root.classList.toggle(
            "reduce-motion",
            preferences.reduceMotion
        );

        root.lang = preferences.language;

    }, [preferences, isLoaded]);

    const updatePreference = useCallback(
        <K extends keyof GardenPreferences>(
            key: K,
            value: GardenPreferences[K]
        ) => {
            setPreferences((prev) => ({
                ...prev,
                [key]: value,
            }));
        },
        []
    );

    const setLanguage = useCallback(
        async (language: Language) => {
            if (!isSupportedLanguage(language)) return;

            await i18n.changeLanguage(language);

            setPreferences((prev) => ({
                ...prev,
                language,
            }));

            document.documentElement.lang = language;

            localStorage.setItem(
                LANGUAGE_STORAGE_KEY,
                language
            );
        },
        []
    );

    const savePreferences = useCallback(() => {
        try {
            localStorage.setItem(
                PREFERENCES_STORAGE_KEY,
                JSON.stringify(preferences)
            );

            localStorage.setItem(
                LANGUAGE_STORAGE_KEY,
                preferences.language
            );

        } catch (error) {
            console.error(
                "Could not save preferences:",
                error
            );
        }
    }, [preferences]);

    const resetPreferences = useCallback(async () => {
        await i18n.changeLanguage(DEFAULT_LANGUAGE);

        setPreferences(DEFAULT_PREFERENCES);

        document.documentElement.lang = DEFAULT_LANGUAGE;

        localStorage.removeItem(PREFERENCES_STORAGE_KEY);
        localStorage.removeItem(LANGUAGE_STORAGE_KEY);

    }, []);

    return (
        <PreferencesContext.Provider
            value={{
                preferences,
                isLoaded,
                updatePreference,
                setLanguage,
                savePreferences,
                resetPreferences,
                t,
            }}
        >
            {children}
        </PreferencesContext.Provider>
    );
}

export function usePreferences() {
    const context = useContext(PreferencesContext);

    if (!context) {
        throw new Error(
            "usePreferences must be used within PreferencesProvider"
        );
    }

    return context;
}