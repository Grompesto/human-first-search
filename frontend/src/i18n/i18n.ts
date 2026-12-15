import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import { DEFAULT_LANGUAGE } from "./config";

import enCommon from "./locales/en/common.json";
import enSearch from "./locales/en/search.json";
import enSettings from "./locales/en/settings.json";

import plCommon from "./locales/pl/common.json";
import plSearch from "./locales/pl/search.json";
import plSettings from "./locales/pl/settings.json";

import ukCommon from "./locales/uk/common.json";
import ukSearch from "./locales/uk/search.json";
import ukSettings from "./locales/uk/settings.json";

const resources = {
    en: {
        common: enCommon,
        search: enSearch,
        settings: enSettings,
    },
    pl: {
        common: plCommon,
        search: plSearch,
        settings: plSettings,
    },
    uk: {
        common: ukCommon,
        search: ukSearch,
        settings: ukSettings,
    },
};

let initializationPromise: Promise<void> | null = null;

export function initializeI18n(): Promise<void> {
    if (i18n.isInitialized) {
        return Promise.resolve();
    }

    if (!initializationPromise) {
        initializationPromise = i18n
            .use(initReactI18next)
            .init({
                resources,
                lng: DEFAULT_LANGUAGE,
                fallbackLng: DEFAULT_LANGUAGE,

                supportedLngs: ["en", "pl", "uk"],

                ns: ["common", "search", "settings"],
                defaultNS: "common",

                interpolation: {
                    escapeValue: false,
                },

                react: {
                    useSuspense: false,
                },
            })
            .then(() => undefined)
            .catch((error: unknown) => {
                initializationPromise = null;
                throw error;
            });
    }

    return initializationPromise;
}

export async function changeAppLanguage(
    language: "en" | "pl" | "uk"
): Promise<void> {
    await initializeI18n();

    await i18n.changeLanguage(language);
}

export default i18n;