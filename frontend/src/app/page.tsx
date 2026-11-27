'use client';

import SearchForm from "@/features/search/components/SearchForm";
import SearchHeading from "@/features/search/components/SearchHeading";
import SearchResults from "@/features/search/components/SearchResults";
import type { SearchResult } from "@/features/search/types/search";
import SearchSettings from "@/features/search/components/SearchSettings";
import { useState } from 'react';

export default function Home() {
  const [aiStrictness, setAiStrictness] = useState<number>(50);
  const [status, setStatus] = useState<"idle" | "loading" | "success" | "error">("idle");
  const [lastQuery, setLastQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);

  const hasSearched = status === "success" || status === "loading";

  async function handleSearch(query: string) {
    if (!query.trim()) return;
    
    setLastQuery(query);
    setStatus("loading");

    try {
      const response = await fetch("http://127.0.0.1:8000/api/v1/search", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          query: query,
          ai_strictness: aiStrictness,
          limit: 10,
        }),
      });

      if (!response.ok) {
        throw new Error(`Server error: ${response.statusText}`);
      }

      const data = await response.json();
      
      setResults(data.results);
      setStatus("success");
    } catch (error) {
      console.error("Error during search process:", error);
      setStatus("error");
    }
  }

  function handleRetry() {
    if (lastQuery) {
      handleSearch(lastQuery);
    }
  }

  return (
    <main className={`min-h-screen bg-background px-4 py-10 transition-all duration-500 ${hasSearched ? 'flex flex-col justify-start' : 'flex flex-col justify-center'}`}>
      <div className="flex flex-col gap-6 mx-auto max-w-5xl w-full">
        <SearchHeading title="Garden Search" subtitle="Discover the natural web." />
        <SearchForm onSearch={handleSearch} />
        <SearchSettings /> 
        <SearchResults 
          results={results} 
          status={status} 
          onRetry={handleRetry}
        />
      </div>
    </main>
  );
}