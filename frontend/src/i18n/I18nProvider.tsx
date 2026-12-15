"use client";

import { useEffect, useState, type ReactNode } from "react";
import { I18nextProvider } from "react-i18next";

import i18n, { initializeI18n } from "./i18n";

type I18nProviderProps = {
    children: ReactNode;
};

export default function I18nProvider({
    children,
}: I18nProviderProps) {
    const [isReady, setIsReady] = useState(i18n.isInitialized);
    const [hasError, setHasError] = useState(false);

    useEffect(() => {
        let cancelled = false;

        initializeI18n()
            .then(() => {
                if (!cancelled) {
                    setIsReady(true);
                }
            })
            .catch((error: unknown) => {
                console.error("i18next initialization failed:", error);

                if (!cancelled) {
                    setHasError(true);
                }
            });

        return () => {
            cancelled = true;
        };
    }, []);

    if (hasError) {
        return (
            <div className="flex min-h-screen items-center justify-center">
                Failed to initialize application translations.
            </div>
        );
    }

    if (!isReady) {
        return null;
    }

    return (
        <I18nextProvider i18n={i18n}>
            {children}
        </I18nextProvider>
    );
}