"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import SearchBar from "../../components/SearchBar";
import FeedItemComponent from "../../components/FeedItem";
import { getFeed, FeedItem } from "../../lib/api";

export default function Home() {
  const router = useRouter();
  const [feedItems, setFeedItems] = useState<FeedItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function loadFeed() {
      try {
        const response = await getFeed(10);
        setFeedItems(response.items);
      } catch (err) {
        setError("Unable to load recent openings.");
      } finally {
        setLoading(false);
      }
    }
    loadFeed();
  }, []);

  function handleSearch(query: string) {
    router.push(`/search?q=${encodeURIComponent(query)}`);
  }

  return (
    <div className="flex flex-col flex-1">
      {/* Hero Section */}
      <section className="flex flex-col items-center justify-center gap-6 bg-gradient-to-b from-blue-50 to-white px-4 py-20 dark:from-gray-900 dark:to-gray-950">
        <h1 className="text-center text-4xl font-bold tracking-tight text-gray-900 dark:text-gray-100 sm:text-5xl">
          Global Admission Intelligence
        </h1>
        <p className="max-w-xl text-center text-lg text-gray-600 dark:text-gray-400">
          Search and discover university admission programs worldwide. Track
          deadlines, compare requirements, and find your next opportunity.
        </p>
        <div className="w-full max-w-xl">
          <SearchBar onSearch={handleSearch} />
        </div>
      </section>

      {/* Recent Openings Section */}
      <section className="mx-auto w-full max-w-3xl px-4 py-12">
        <h2 className="mb-6 text-2xl font-semibold text-gray-900 dark:text-gray-100">
          Recent Openings
        </h2>

        {loading && (
          <p className="text-sm text-gray-500 dark:text-gray-400">
            Loading recent openings...
          </p>
        )}

        {error && (
          <p className="text-sm text-red-600 dark:text-red-400">{error}</p>
        )}

        {!loading && !error && feedItems.length === 0 && (
          <p className="text-sm text-gray-500 dark:text-gray-400">
            No recent openings to display.
          </p>
        )}

        {!loading && !error && feedItems.length > 0 && (
          <div className="flex flex-col gap-3">
            {feedItems.map((item) => (
              <FeedItemComponent key={item._id} item={item} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
