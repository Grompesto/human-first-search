'use client';

import SearchForm from "@/features/search/components/SearchForm";
import SearchHeading from "@/features/search/components/SearchHeading";
import SearchResults from "@/features/search/components/SearchResults";
import SearchSettings, { type SortOption, type SourceFilter } from "@/features/search/components/SearchSettings";
import SearchCategoryTabs, { type SearchCategory } from "@/features/search/components/SearchCategoryTabs";
import GardenBasket from "@/features/search/components/GardenBasket";
import type { SearchResult } from "@/features/search/types/search";
import { compareAIScores } from "@/features/search/utils/aiScore";
import { ChevronLeft, ChevronRight } from "lucide-react";
import RootBackground from "@/features/search/components/RootBackground";
import { useState, useMemo, useRef } from 'react'

const ITEMS_PER_PAGE = 20;
const API_BASE_URL = (process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000").replace(/\/+$/, "");

export default function Home() {
  const [aiStrictness, setAiStrictness] = useState<number>(0);
  const [sortBy, setSortBy] = useState<SortOption>("best_match");
  const [sourceFilter, setSourceFilter] = useState<SourceFilter>("all");
  const [activeCategory, setActiveCategory] = useState<SearchCategory>("all");
  const [currentPage, setCurrentPage] = useState<number>(1);
  const [isFiltersCollapsed, setIsFiltersCollapsed] = useState<boolean>(false);

  const [status, setStatus] = useState<"idle" | "loading" | "success" | "error">("idle");
  const [lastQuery, setLastQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [savedResults, setSavedResults] = useState<SearchResult[]>([]);

  const hasSearched = status !== "idle";
  const headingRef = useRef<HTMLDivElement>(null);

  const savedIds = useMemo(
    () => new Set(savedResults.map((item) => item.id)),
    [savedResults]
  );

  const filteredResults = useMemo(() => {
    let filtered = [...results];

    if (activeCategory === "articles") {
      filtered = filtered.filter(
        (r) =>
          !r.url.toLowerCase().includes("youtube.com") &&
          !r.url.toLowerCase().includes("reddit.com")
      );
    } else if (activeCategory === "images") {
      filtered = filtered.filter((r) =>
        /(commons\.wikimedia|unsplash|flickr|imgur|\.(jpg|jpeg|png|webp|svg))/i.test(r.url)
      );
    } else if (activeCategory === "videos") {
      filtered = filtered.filter((r) =>
        /(youtube\.com|youtu\.be|vimeo\.com)/i.test(r.url)
      );
    } else if (activeCategory === "discussions") {
      filtered = filtered.filter((r) =>
        /(reddit\.com|news\.ycombinator|stackoverflow|forum|talk:|discussion)/i.test(
          `${r.url} ${r.title}`
        )
      );
    }

    if (sourceFilter === "wikipedia") {
      filtered = filtered.filter((r) => r.url.toLowerCase().includes("wikipedia.org"));
    } else if (sourceFilter === "other") {
      filtered = filtered.filter((r) => !r.url.toLowerCase().includes("wikipedia.org"));
    }

    if (sortBy === "human_first") {
      filtered.sort((a, b) => compareAIScores(a.ai_score, b.ai_score));
    } else if (sortBy === "keyword_match") {
      filtered.sort((a, b) => b.relevance_score - a.relevance_score);
    }

    return filtered;
  }, [results, activeCategory, sourceFilter, sortBy]);

  const totalPages = Math.max(1, Math.ceil(filteredResults.length / ITEMS_PER_PAGE));
  const safeCurrentPage = Math.min(currentPage, totalPages);

  const paginatedResults = useMemo(() => {
    const startIndex = (safeCurrentPage - 1) * ITEMS_PER_PAGE;
    return filteredResults.slice(startIndex, startIndex + ITEMS_PER_PAGE);
  }, [filteredResults, safeCurrentPage]);

  function handlePageChange(page: number) {
    setCurrentPage(page);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function handleToggleSave(result: SearchResult) {
    setSavedResults((prev) => {
      const exists = prev.some((item) => item.id === result.id);
      if (exists) {
        return prev.filter((item) => item.id !== result.id);
      }
      return [...prev, result];
    });
  }

  function handleRemoveSaved(id: string) {
    setSavedResults((prev) => prev.filter((item) => item.id !== id));
  }

  function handleClearSaved() {
    setSavedResults([]);
  }

  function handleResetSearch() {
    setStatus("idle");
    setResults([]);
    setLastQuery("");
    setCurrentPage(1);
  }

  async function handleSearch(query: string) {
    if (!query.trim()) return;

    setLastQuery(query);
    setCurrentPage(1);
    setStatus("loading");

    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/search`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          query: query,
          ai_strictness: aiStrictness,
          limit: 50,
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
    <main
    className={`relative isolate min-h-screen bg-background px-4 md:px-10 transition-all duration-500 ease-in-out ${
      hasSearched
        ? "py-5 flex flex-col justify-start"
        : "py-16 flex flex-col justify-center items-center"
    }`}
  >
    <RootBackground hasSearched={hasSearched} titleRef={headingRef} />
    <div
      className={`relative z-10 w-full transition-all duration-500 ${
        hasSearched
          ? "flex flex-col gap-6"
          : "max-w-2xl flex flex-col gap-6 mx-auto items-center"
      }`}
    >
      {hasSearched ? (
        <>
          {/* TOP SECTION */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">

            {/* LEFT COLUMN: SEARCH + FILTERS */}
            <div className="lg:col-span-7 flex flex-col gap-3 w-full">
              <div ref={headingRef} className="w-fit">
                <SearchHeading
                  title="Garden Search"
                  subtitle="Discover the natural web."
                  compact
                  onClick={handleResetSearch}
                />
              </div>

              <SearchForm onSearch={handleSearch} />

              <SearchSettings
                              strictness={aiStrictness}
                              onStrictnessChange={setAiStrictness}
                              sortBy={sortBy}
                              onSortByChange={(sort) => {
                                setSortBy(sort);
                                setCurrentPage(1);
                              }}
                              sourceFilter={sourceFilter}
                              onSourceFilterChange={(src) => {
                                setSourceFilter(src);
                                setCurrentPage(1);
                              }}
                              isCollapsed={isFiltersCollapsed}
                              onToggleCollapse={() =>
                                setIsFiltersCollapsed((prev) => !prev)
                              }
                            />
              
              <SearchCategoryTabs
                activeCategory={activeCategory}
                onCategoryChange={(cat: SearchCategory) => {
                  setActiveCategory(cat);
                  setCurrentPage(1);
                }}
              />

              
            </div>

            {/* RIGHT COLUMN: GARDEN BASKET */}
            <div className="lg:col-span-5 w-full">
              <GardenBasket
                savedResults={savedResults}
                onRemove={handleRemoveSaved}
                onClear={handleClearSaved}
              />
            </div>
          </div>

          {/* DIVIDER */}
          <div className="border-t border-[#82966A]/20" />

          {/* BOTTOM SECTION */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">

            {/* LEFT COLUMN: SEARCH RESULTS */}
            <div className="lg:col-span-7 flex flex-col gap-6">
              <SearchResults
                results={paginatedResults}
                status={status}
                onRetry={handleRetry}
                savedIds={savedIds}
                onToggleSave={handleToggleSave}
              />

              {status === "success" && totalPages > 1 && (
                <nav
                  aria-label="Search results pagination"
                  className="flex items-center justify-between pt-4 pb-8 border-t border-[#82966A]/20"
                >
                  <button
                    type="button"
                    disabled={safeCurrentPage <= 1}
                    onClick={() => handlePageChange(safeCurrentPage - 1)}
                    className="flex items-center gap-1.5 px-4 py-2 rounded-xl text-sm font-medium border border-[#82966A]/30 bg-card/90 text-olive hover:bg-[#82966A]/10 disabled:opacity-40 disabled:pointer-events-none transition-all"
                  >
                    <ChevronLeft className="w-4 h-4" />
                    <span>Previous</span>
                  </button>

                  <div className="flex items-center gap-1.5">
                    {Array.from(
                      { length: totalPages },
                      (_, idx) => idx + 1
                    ).map((page) => (
                      <button
                        key={page}
                        type="button"
                        onClick={() => handlePageChange(page)}
                        className={`w-9 h-9 rounded-xl text-sm font-medium transition-all ${
                          safeCurrentPage === page
                            ? "bg-primary text-primary-foreground shadow-xs"
                            : "bg-card/80 text-foreground border border-[#82966A]/25 hover:bg-[#82966A]/15"
                        }`}
                      >
                        {page}
                      </button>
                    ))}
                  </div>

                  <button
                    type="button"
                    disabled={safeCurrentPage >= totalPages}
                    onClick={() => handlePageChange(safeCurrentPage + 1)}
                    className="flex items-center gap-1.5 px-4 py-2 rounded-xl text-sm font-medium border border-[#82966A]/30 bg-card/90 text-olive hover:bg-[#82966A]/10 disabled:opacity-40 disabled:pointer-events-none transition-all"
                  >
                    <span>Next</span>
                    <ChevronRight className="w-4 h-4" />
                  </button>
                </nav>
              )}
            </div>

          </div>
        </>
      ) : (
        /* INITIAL SEARCH SCREEN */
        <div className="w-full flex flex-col gap-6 items-center">
          <div ref={headingRef} className="w-fit">
            <SearchHeading
              title="Garden Search"
              subtitle="Discover the natural web."
            />
          </div>

          <SearchForm onSearch={handleSearch} />

          <SearchSettings
            strictness={aiStrictness}
            onStrictnessChange={setAiStrictness}
            sortBy={sortBy}
            onSortByChange={(sort) => {
              setSortBy(sort);
              setCurrentPage(1);
            }}
            sourceFilter={sourceFilter}
            onSourceFilterChange={(src) => {
              setSourceFilter(src);
              setCurrentPage(1);
            }}
            isCollapsed={isFiltersCollapsed}
            onToggleCollapse={() =>
              setIsFiltersCollapsed((prev) => !prev)
            }
          />
        </div>
      )}
    </div>
  </main>
);
}
