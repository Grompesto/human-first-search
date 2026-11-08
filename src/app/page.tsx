'use client';

import SearchForm from "@/features/search/components/SearchForm";
import SearchHeading from "@/features/search/components/SearchHeading";
import SearchResults from "@/features/search/components/SearchResults";
import type { SearchResult } from "@/features/search/types/search";
import SearchSettings from "@/features/search/components/SearchSettings";
import EmptySearchResults from "@/features/search/components/EmptySearchResults";

export default function Home() {
  const mockResults: SearchResult[] = [
    {
      id: "1",
      title: "Example Result 1",
      url: "https://example.com/1",
      excerpt: "This is an example search result.",
      aiScore: 10
    },
    {
      id: "2",
      title: "Example Result 2",
      url: "https://example.com/2",
      excerpt: "This is another example search result.",
      aiScore: 60
    }, 
    {
      id: "3",
      title: "Example Result 3",
      url: "https://example.com/3",
      excerpt: "This is a third example search result.",
      aiScore: 90
    }
  ];

  function handleSearch(query: string) {
    console.log("Searching for:", query);
  }

  return (
    <main className="min-h-screen bg-background px-4 py-10">
      <div className="flex flex-col gap-6 mx-auto max-w-5xl w-full">
        <SearchHeading title="Garden Search" 
        subtitle="Discover the natural web." />
        <SearchForm onSearch={handleSearch} />
        <SearchSettings />
      </div>
      <div>
        <SearchResults results={mockResults} />
        <EmptySearchResults />
      </div>
    </main>
  );
}