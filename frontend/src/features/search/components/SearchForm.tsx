'use client';

import { Field } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { useState, type FormEvent } from "react";

type SearchFormProps = {
    onSearch: (query: string) => void;
}

export default function SearchForm({ onSearch }: SearchFormProps) {
    const [query, setQuery] = useState("");
    function handleSubmit(e: FormEvent<HTMLFormElement>) {
        e.preventDefault();
        if (query.trim() === "") return;
        
        onSearch(query.trim());
    }

    return (
            <form onSubmit={handleSubmit} className="flex flex-col gap-4 items-center w-full">
                <Field orientation="horizontal" className="max-w-2xl w-full">
                    <Input value={query} 
                    onChange={e => setQuery(e.target.value)} 
                    type="search" 
                    placeholder="Search the web..."
                    aria-label="Search query"
                    className="rounded-xl border-border "/>
                    <Button type="submit" 
                    className="bg-primary hover:bg-primary/90 shadow-sm"
                    >Search</Button>
                    
                </Field>
            </form>
    );
}