"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { ChevronUp, Code2, Mail } from "lucide-react";

export default function AboutTheGarden() {
    const [isOpen, setIsOpen] = useState(false);
    const { t } = useTranslation("common");

    return (
        <section className="fixed bottom-0 left-0 z-10 w-full">
            <button
                type="button"
                onClick={() => setIsOpen((prev) => !prev)}
                aria-expanded={isOpen}
                aria-controls="about-garden-content"
                className="flex w-full items-center justify-center gap-3
                    border-t border-[#82966A]/25
                    bg-background/95 px-4 py-3
                    text-xs font-semibold tracking-[0.2em] text-olive
                    shadow-[0_-4px_15px_rgba(0,0,0,0.04)]
                    backdrop-blur-md transition-colors
                    hover:bg-[#82966A]/10"
            >
                {t("aboutTheGarden")}

                <ChevronUp
                    className={`h-4 w-4 transition-transform duration-300 ${
                        isOpen ? "rotate-180" : ""
                    }`}
                    aria-hidden="true"
                />
            </button>

            <div
                id="about-garden-content"
                aria-hidden={!isOpen}
                className={`grid transition-[grid-template-rows,opacity] duration-300 ease-in-out ${
                    isOpen
                        ? "grid-rows-[1fr] opacity-100"
                        : "grid-rows-[0fr] opacity-0"
                }`}
            >
                <div className="overflow-hidden">
                    <div className="border-t border-[#82966A]/20 bg-background/98 px-6 py-7 shadow-[0_-8px_25px_rgba(0,0,0,0.05)]">
                        <div className="mx-auto max-w-3xl">
                            <div className="text-center">
                                <h2 className="mb-3 text-lg font-semibold text-foreground">
                                    {t("aboutProjectTitle")}
                                </h2>

                                <p className="mx-auto max-w-2xl text-sm leading-relaxed text-muted-foreground">
                                    {t("aboutProjectDescription")}
                                </p>
                            </div>

                            <div className="mt-6 flex flex-col items-center justify-center gap-4 sm:flex-row sm:gap-8">
                                <a
                                    href="mailto:viktorsolomonov2007@gmail.com"
                                    className="flex items-center gap-2 text-sm text-muted-foreground transition-colors hover:text-olive"
                                >
                                    <Mail className="h-4 w-4" />
                                    {t("contactTeam")}
                                </a>

                                <a
                                    href="https://github.com/Grompesto/human-first-search"
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="flex items-center gap-2 text-sm text-muted-foreground transition-colors hover:text-olive"
                                >
                                    <Code2 className="h-4 w-4" />
                                    GitHub
                                </a>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </section>
    );
}