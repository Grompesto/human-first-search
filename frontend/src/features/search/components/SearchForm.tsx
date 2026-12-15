"use client";

import { Field } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

type SearchFormProps = {
    onSearch: (query: string) => void;
};

export default function SearchForm({ onSearch }: SearchFormProps) {
    const [query, setQuery] = useState("");
    const { t } = useTranslation("search");

    function handleSubmit(e: FormEvent<HTMLFormElement>) {
        e.preventDefault();

        if (query.trim() === "") return;

        onSearch(query.trim());
    }

    return (
        <form
            onSubmit={handleSubmit}
            className="flex flex-col gap-4 items-center w-full"
        >
            <Field orientation="horizontal" className="max-w-2xl w-full gap-3">
                <Input
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    type="search"
                    placeholder={t("placeholder")}
                    aria-label={t("inputLabel")}
                    className="
                        bg-card/90 backdrop-blur-sm
                        rounded-2xl
                        border border-[#82966A]/30
                        px-4 py-6 text-base
                        shadow-sm
                        focus-visible:border-[#68764D]
                        focus-visible:ring-[#82966A]/20
                    "
                />

                <Button
                    type="submit"
                    className="
                        bg-primary hover:bg-primary/90
                        text-primary-foreground
                        font-medium
                        px-6 py-6
                        rounded-2xl
                        shadow-sm shadow-[#82966A]/10
                        transition-all duration-300
                        hover:scale-[1.02]
                    "
                >
                    {t("submit")}
                </Button>
            </Field>
        </form>
    );
}