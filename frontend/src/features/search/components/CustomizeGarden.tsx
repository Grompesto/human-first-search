"use client";

import { useEffect, useState } from "react";
import {
  Settings,
  X,
  Globe,
  Palette,
  Accessibility,
  Search,
  RotateCcw,
} from "lucide-react";

import { usePreferences } from "@/features/settings/context/PreferencesContext";

import type { Language } from "@/i18n/config";

export default function CustomizeGarden() {
  const {
    preferences,
    isLoaded,
    updatePreference,
    setLanguage,
    savePreferences,
    resetPreferences,
    t,
  } = usePreferences();

  const [isOpen, setIsOpen] = useState(false);
  const [saved, setSaved] = useState(false);
  const [isChangingLanguage, setIsChangingLanguage] = useState(false);
  const [languageError, setLanguageError] = useState(false);

  async function handleLanguageChange(language: Language) {
    setIsChangingLanguage(true);
    setLanguageError(false);
    setSaved(false);

    try {
      await setLanguage(language);
    } catch (error) {
      console.error("Could not change application language:", error);
      setLanguageError(true);
    } finally {
      setIsChangingLanguage(false);
    }
  }
  useEffect(() => {
  if (!isOpen) return;

  const previousOverflow = document.body.style.overflow;
  document.body.style.overflow = "hidden";

  function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setIsOpen(false);
      }
    }

    window.addEventListener("keydown", handleKeyDown);

    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [isOpen]);
  
  function handleSave() {
    savePreferences();
    setSaved(true);
  }

  async function handleReset() {
    try {
      await resetPreferences();
      setSaved(false);
      setLanguageError(false);
    } catch (error) {
      console.error("Could not reset preferences:", error);
    }
  }

  if (!isLoaded) return null;

  return (
    <>
      <button
        type="button"
        onClick={() => setIsOpen(true)}
        aria-label={t("settings:title")}
        aria-expanded={isOpen}
        className="group fixed right-5 top-5 z-40 flex items-center gap-2
                   rounded-full border border-[#82966A]/30
                   bg-card/90 px-3 py-3 shadow-sm backdrop-blur-md
                   text-olive hover:bg-[#82966A]/10
                   hover:px-5 transition-all duration-300"
      >
        <Settings className="h-5 w-5 shrink-0 transition-transform duration-500 group-hover:rotate-90" />

        <span
          className="max-w-0 overflow-hidden whitespace-nowrap
                     opacity-0 transition-all duration-300
                     group-hover:max-w-52 group-hover:opacity-100
                     group-focus-visible:max-w-52
                     group-focus-visible:opacity-100"
        >
          {t("settings:title")}
        </span>
      </button>

      {isOpen && (
        <div
          className="fixed inset-0 z-50 bg-black/30 backdrop-blur-sm"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) {
              setIsOpen(false);
            }
          }}
        >
          <aside
            role="dialog"
            aria-modal="true"
            aria-labelledby="customize-title"
            className="absolute right-0 top-0 flex h-full w-full max-w-md
                       flex-col overflow-y-auto border-l
                       border-[#82966A]/20 bg-background
                       shadow-2xl animate-in slide-in-from-right duration-300"
          >
            <div
              className="flex items-center justify-between border-b
                         border-[#82966A]/20 p-6"
            >
              <div className="flex items-center gap-3">
                <div className="rounded-full bg-[#82966A]/10 p-2">
                  <Settings className="h-6 w-6 text-olive" />
                </div>

                <div>
                  <h2
                    id="customize-title"
                    className="text-lg font-semibold"
                  >
                    {t("settings:title")}
                  </h2>

                  <p className="text-sm text-muted-foreground">
                    {t("settings:subtitle")}
                  </p>
                </div>
              </div>

              <button
                type="button"
                onClick={() => setIsOpen(false)}
                aria-label={t("common:close")}
                className="rounded-full p-2 hover:bg-muted transition-colors"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="flex-1 space-y-8 p-6">
              <section className="space-y-3">
                <div className="flex items-center gap-2">
                  <Globe className="h-5 w-5 text-olive" />
                  <h3 className="font-semibold">
                    {t("settings:language")}
                  </h3>
                </div>

                <select
                  value={preferences.language}
                  disabled={isChangingLanguage}
                  onChange={(event) =>
                    handleLanguageChange(event.target.value as Language)
                  }
                  aria-label={t("settings:language")}
                  className="w-full rounded-xl border border-[#82966A]/30
                             bg-card px-4 py-3 text-sm outline-none
                             focus:ring-2 focus:ring-[#82966A]/40
                             disabled:opacity-50"
                >
                  <option value="en">English</option>
                  <option value="pl">Polski</option>
                  <option value="uk">Українська</option>
                </select>

                {isChangingLanguage && (
                  <p className="text-xs text-muted-foreground" role="status">
                    {t("settings:loadingLanguage")}
                  </p>
                )}

                {languageError && (
                  <p role="alert" className="text-xs text-destructive">
                    {t("settings:languageError")}
                  </p>
                )}
              </section>

              <section className="space-y-3">
                <div className="flex items-center gap-2">
                  <Palette className="h-5 w-5 text-olive" />
                  <h3 className="font-semibold">
                    {t("settings:appearance")}
                  </h3>
                </div>

                <label className="block space-y-1">
                  <span className="text-sm text-muted-foreground">
                    {t("settings:theme")}
                  </span>

                  <select
                    value={preferences.theme}
                    onChange={(event) => {
                      updatePreference(
                        "theme",
                        event.target.value as "system" | "light" | "dark"
                      );
                      setSaved(false);
                    }}
                    className="w-full rounded-xl border border-[#82966A]/30
                               bg-card px-4 py-3 text-sm outline-none
                               focus:ring-2 focus:ring-[#82966A]/40"
                  >
                    <option value="system">
                      {t("settings:system")}
                    </option>
                    <option value="light">
                      {t("settings:light")}
                    </option>
                    <option value="dark">
                      {t("settings:dark")}
                    </option>
                  </select>
                </label>
              </section>

              <section className="space-y-3">
                <div className="flex items-center gap-2">
                  <Accessibility className="h-5 w-5 text-olive" />
                  <h3 className="font-semibold">
                    {t("settings:accessibility")}
                  </h3>
                </div>

                <label className="block space-y-1">
                  <span className="text-sm text-muted-foreground">
                    {t("settings:textSize")}
                  </span>

                  <select
                    value={preferences.textSize}
                    onChange={(event) => {
                      updatePreference(
                        "textSize",
                        event.target.value as "small" | "normal" | "large"
                      );
                      setSaved(false);
                    }}
                    className="w-full rounded-xl border border-[#82966A]/30
                               bg-card px-4 py-3 text-sm outline-none
                               focus:ring-2 focus:ring-[#82966A]/40"
                  >
                    <option value="small">
                      {t("settings:small")}
                    </option>
                    <option value="normal">
                      {t("settings:normal")}
                    </option>
                    <option value="large">
                      {t("settings:large")}
                    </option>
                  </select>
                </label>

                <label className="flex items-center justify-between
                                  rounded-xl border border-[#82966A]/20
                                  bg-card p-4"
                >
                  <span className="text-sm">
                    {t("settings:reduceMotion")}
                  </span>

                  <input
                    type="checkbox"
                    checked={preferences.reduceMotion}
                    onChange={(event) => {
                      updatePreference(
                        "reduceMotion",
                        event.target.checked
                      );
                      setSaved(false);
                    }}
                    className="h-4 w-4 accent-[#82966A]"
                  />
                </label>
              </section>

              <section className="space-y-3">
                <div className="flex items-center gap-2">
                  <Search className="h-5 w-5 text-olive" />
                  <h3 className="font-semibold">
                    {t("settings:searchPreferences")}
                  </h3>
                </div>

                <label className="block space-y-1">
                  <span className="text-sm text-muted-foreground">
                    {t("settings:defaultSorting")}
                  </span>

                  <select
                    value={preferences.defaultSorting}
                    onChange={(event) => {
                      updatePreference(
                        "defaultSorting",
                        event.target.value as
                          | "best_match"
                          | "human_first"
                          | "keyword_match"
                      );
                      setSaved(false);
                    }}
                    className="w-full rounded-xl border border-[#82966A]/30
                               bg-card px-4 py-3 text-sm outline-none
                               focus:ring-2 focus:ring-[#82966A]/40"
                  >
                    <option value="best_match">
                      {t("settings:bestMatch")}
                    </option>

                    <option value="human_first">
                      {t("settings:humanFirst")}
                    </option>

                    <option value="keyword_match">
                      {t("settings:keywordMatch")}
                    </option>
                  </select>
                </label>
              </section>
            </div>

            <div
              className="flex items-center gap-3 border-t
                         border-[#82966A]/20 p-6"
            >
              <button
                type="button"
                onClick={handleReset}
                className="flex items-center gap-2 rounded-xl
                           border border-[#82966A]/30 px-4 py-3
                           text-sm hover:bg-[#82966A]/10 transition-colors"
              >
                <RotateCcw className="h-4 w-4" />
                {t("common:reset")}
              </button>

              <button
                type="button"
                onClick={handleSave}
                className="flex-1 rounded-xl bg-primary px-4 py-3
                           text-sm font-medium text-primary-foreground
                           hover:opacity-90 transition-opacity"
              >
                {saved ? t("settings:saved") : t("common:save")}
              </button>
            </div>
          </aside>
        </div>
      )}
    </>
  );
}