"use client";

import { useSearchParams, useRouter } from "next/navigation";
import { useEffect, useState, useCallback, Suspense } from "react";
import SearchBar from "../../../components/SearchBar";
import ProgramCard from "../../../components/ProgramCard";
import FilterPanel from "../../../components/FilterPanel";
import {
  searchPrograms,
  SearchFilters,
  ProgramRecord,
} from "../../../lib/api";

function SearchContent() {
  const searchParams = useSearchParams();
  const router = useRouter();

  const initialQuery = searchParams.get("q") || "";
  const [query, setQuery] = useState(initialQuery);
  const [filters, setFilters] = useState<SearchFilters>({});
  const [results, setResults] = useState<ProgramRecord[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasSearched, setHasSearched] = useState(false);
  const [filterOpen, setFilterOpen] = useState(false);

  const performSearch = useCallback(
    async (searchQuery: string, searchFilters: SearchFilters) => {
      if (!searchQuery.trim()) return;

      setLoading(true);
      setError(null);
      setHasSearched(true);

      try {
        const response = await searchPrograms(searchQuery, searchFilters);
        setResults(response.results);
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to load data. Please try again."
        );
        setResults([]);
      } finally {
        setLoading(false);
      }
    },
    []
  );

  // Run search on initial load if query param exists
  useEffect(() => {
    if (initialQuery) {
      performSearch(initialQuery, filters);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function handleSearch(newQuery: string) {
    setQuery(newQuery);
    router.push(`/search?q=${encodeURIComponent(newQuery)}`);
    performSearch(newQuery, filters);
  }

  function handleFiltersChange(newFilters: SearchFilters) {
    setFilters(newFilters);
    if (query.trim()) {
      performSearch(query, newFilters);
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      {/* Header with search bar */}
      <header className="border-b border-gray-200 bg-white px-4 py-4 dark:border-gray-700 dark:bg-gray-800">
        <div className="mx-auto max-w-7xl">
          <div className="flex items-center gap-4">
            <a
              href="/"
              className="text-lg font-semibold text-gray-900 dark:text-gray-100 whitespace-nowrap"
            >
              Admission Intel
            </a>
            <SearchBar initialQuery={query} onSearch={handleSearch} />
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-7xl px-4 py-6">
        {/* Mobile filter toggle */}
        <button
          type="button"
          onClick={() => setFilterOpen(!filterOpen)}
          className="mb-4 flex items-center gap-2 rounded-md border border-gray-300 px-3 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 dark:border-gray-600 dark:text-gray-300 dark:hover:bg-gray-700 lg:hidden"
          aria-expanded={filterOpen}
          aria-controls="filter-panel"
        >
          <svg
            xmlns="http://www.w3.org/2000/svg"
            className="h-4 w-4"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M3 4a1 1 0 011-1h16a1 1 0 011 1v2.586a1 1 0 01-.293.707l-6.414 6.414a1 1 0 00-.293.707V17l-4 4v-6.586a1 1 0 00-.293-.707L3.293 7.293A1 1 0 013 6.586V4z"
            />
          </svg>
          Filters
        </button>

        <div className="flex flex-col gap-6 lg:flex-row">
          {/* Filter sidebar */}
          <div
            id="filter-panel"
            className={`${filterOpen ? "block" : "hidden"} lg:block lg:flex-shrink-0`}
          >
            <FilterPanel
              initialFilters={filters}
              onFiltersChange={handleFiltersChange}
            />
          </div>

          {/* Results area */}
          <main className="flex-1" aria-live="polite">
            {/* Loading state */}
            {loading && (
              <div className="flex items-center justify-center py-16">
                <div className="flex flex-col items-center gap-3">
                  <div
                    className="h-8 w-8 animate-spin rounded-full border-4 border-gray-300 border-t-blue-600"
                    role="status"
                    aria-label="Loading search results"
                  />
                  <p className="text-sm text-gray-500 dark:text-gray-400">
                    Searching programs...
                  </p>
                </div>
              </div>
            )}

            {/* Error state */}
            {!loading && error && (
              <div className="rounded-lg border border-red-200 bg-red-50 p-6 text-center dark:border-red-800 dark:bg-red-900/20">
                <p className="text-sm text-red-700 dark:text-red-400">
                  {error}
                </p>
                <button
                  type="button"
                  onClick={() => performSearch(query, filters)}
                  className="mt-3 rounded-md bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-700 focus:outline-none focus:ring-2 focus:ring-red-500 focus:ring-offset-2"
                >
                  Try again
                </button>
              </div>
            )}

            {/* Empty results */}
            {!loading && !error && hasSearched && results.length === 0 && (
              <div className="rounded-lg border border-gray-200 bg-white p-8 text-center dark:border-gray-700 dark:bg-gray-800">
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  className="mx-auto h-12 w-12 text-gray-400"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                  strokeWidth={1.5}
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
                  />
                </svg>
                <h3 className="mt-3 text-base font-medium text-gray-900 dark:text-gray-100">
                  No programs found
                </h3>
                <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
                  Try broadening your search or adjusting your filters.
                </p>
              </div>
            )}

            {/* Results grid */}
            {!loading && !error && results.length > 0 && (
              <div>
                <p className="mb-4 text-sm text-gray-600 dark:text-gray-400">
                  {results.length} program{results.length !== 1 ? "s" : ""} found
                </p>
                <div className="grid gap-4 sm:grid-cols-1 md:grid-cols-2 xl:grid-cols-3">
                  {results.map((program) => (
                    <ProgramCard key={program._id} program={program} />
                  ))}
                </div>
              </div>
            )}

            {/* Initial state - no search yet */}
            {!loading && !error && !hasSearched && (
              <div className="py-16 text-center">
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  Enter a search query to find programs.
                </p>
              </div>
            )}
          </main>
        </div>
      </div>
    </div>
  );
}

export default function SearchPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-gray-50 dark:bg-gray-900">
          <div
            className="h-8 w-8 animate-spin rounded-full border-4 border-gray-300 border-t-blue-600"
            role="status"
            aria-label="Loading"
          />
        </div>
      }
    >
      <SearchContent />
    </Suspense>
  );
}
