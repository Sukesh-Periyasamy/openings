"use client";

import { useEffect, useState, useCallback } from "react";
import FeedItem from "../../../components/FeedItem";
import {
  getFeed,
  getUpdates,
  FeedItem as FeedItemType,
  UpdateRecord,
} from "../../../lib/api";

type Tab = "feed" | "updates";

const PAGE_SIZE = 20;

export default function FeedPage() {
  const [activeTab, setActiveTab] = useState<Tab>("feed");

  // Feed state
  const [feedItems, setFeedItems] = useState<FeedItemType[]>([]);
  const [feedTotal, setFeedTotal] = useState(0);
  const [feedOffset, setFeedOffset] = useState(0);
  const [feedLoading, setFeedLoading] = useState(false);
  const [feedError, setFeedError] = useState<string | null>(null);

  // Updates state
  const [updates, setUpdates] = useState<UpdateRecord[]>([]);
  const [updatesTotal, setUpdatesTotal] = useState(0);
  const [updatesOffset, setUpdatesOffset] = useState(0);
  const [updatesLoading, setUpdatesLoading] = useState(false);
  const [updatesError, setUpdatesError] = useState<string | null>(null);

  const loadFeed = useCallback(async (offset: number, append: boolean) => {
    setFeedLoading(true);
    setFeedError(null);
    try {
      const res = await getFeed(PAGE_SIZE, offset);
      setFeedItems((prev) => (append ? [...prev, ...res.items] : res.items));
      setFeedTotal(res.count);
      setFeedOffset(offset + res.items.length);
    } catch (err) {
      setFeedError(err instanceof Error ? err.message : "Failed to load feed");
    } finally {
      setFeedLoading(false);
    }
  }, []);

  const loadUpdates = useCallback(async (offset: number, append: boolean) => {
    setUpdatesLoading(true);
    setUpdatesError(null);
    try {
      const res = await getUpdates(PAGE_SIZE, offset);
      setUpdates((prev) => (append ? [...prev, ...res.items] : res.items));
      setUpdatesTotal(res.count);
      setUpdatesOffset(offset + res.items.length);
    } catch (err) {
      setUpdatesError(
        err instanceof Error ? err.message : "Failed to load updates"
      );
    } finally {
      setUpdatesLoading(false);
    }
  }, []);

  useEffect(() => {
    loadFeed(0, false);
    loadUpdates(0, false);
  }, [loadFeed, loadUpdates]);

  const hasMoreFeed = feedOffset < feedTotal;
  const hasMoreUpdates = updatesOffset < updatesTotal;

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      <div className="mx-auto max-w-3xl px-4 py-8 sm:px-6 lg:px-8">
        <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">
          Activity Feed
        </h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
          Latest admission openings and program updates
        </p>

        {/* Tabs */}
        <div className="mt-6 border-b border-gray-200 dark:border-gray-700">
          <nav className="-mb-px flex gap-6" aria-label="Feed tabs">
            <button
              onClick={() => setActiveTab("feed")}
              className={`whitespace-nowrap border-b-2 pb-3 text-sm font-medium transition-colors ${
                activeTab === "feed"
                  ? "border-blue-600 text-blue-600 dark:border-blue-400 dark:text-blue-400"
                  : "border-transparent text-gray-500 hover:border-gray-300 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-300"
              }`}
            >
              Feed ({feedTotal})
            </button>
            <button
              onClick={() => setActiveTab("updates")}
              className={`whitespace-nowrap border-b-2 pb-3 text-sm font-medium transition-colors ${
                activeTab === "updates"
                  ? "border-blue-600 text-blue-600 dark:border-blue-400 dark:text-blue-400"
                  : "border-transparent text-gray-500 hover:border-gray-300 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-300"
              }`}
            >
              Updates ({updatesTotal})
            </button>
          </nav>
        </div>

        {/* Feed Tab */}
        {activeTab === "feed" && (
          <section className="mt-6" aria-label="Feed items">
            {feedError && (
              <div className="rounded-md bg-red-50 p-4 text-sm text-red-700 dark:bg-red-900/20 dark:text-red-400">
                {feedError}
              </div>
            )}

            {!feedLoading && !feedError && feedItems.length === 0 && (
              <p className="py-8 text-center text-sm text-gray-500 dark:text-gray-400">
                No feed items yet.
              </p>
            )}

            <div className="flex flex-col gap-3">
              {feedItems.map((item) => (
                <FeedItem key={item._id} item={item} />
              ))}
            </div>

            {hasMoreFeed && (
              <div className="mt-6 flex justify-center">
                <button
                  onClick={() => loadFeed(feedOffset, true)}
                  disabled={feedLoading}
                  className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-700 disabled:opacity-50 dark:bg-blue-500 dark:hover:bg-blue-600"
                >
                  {feedLoading ? "Loading..." : "Load More"}
                </button>
              </div>
            )}

            {feedLoading && feedItems.length === 0 && (
              <div className="flex justify-center py-8">
                <div className="h-6 w-6 animate-spin rounded-full border-2 border-blue-600 border-t-transparent" />
              </div>
            )}
          </section>
        )}

        {/* Updates Tab */}
        {activeTab === "updates" && (
          <section className="mt-6" aria-label="Update records">
            {updatesError && (
              <div className="rounded-md bg-red-50 p-4 text-sm text-red-700 dark:bg-red-900/20 dark:text-red-400">
                {updatesError}
              </div>
            )}

            {!updatesLoading && !updatesError && updates.length === 0 && (
              <p className="py-8 text-center text-sm text-gray-500 dark:text-gray-400">
                No updates yet.
              </p>
            )}

            <div className="flex flex-col gap-3">
              {updates.map((update) => (
                <article
                  key={update._id}
                  className="rounded-lg border border-gray-200 bg-white p-4 dark:border-gray-700 dark:bg-gray-800"
                >
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                    <div className="min-w-0 flex-1">
                      <span className="inline-flex items-center rounded-full bg-purple-100 px-2 py-0.5 text-xs font-medium text-purple-800 dark:bg-purple-900 dark:text-purple-200">
                        {update.change_type.replace(/_/g, " ")}
                      </span>
                      <h3 className="mt-1.5 text-sm font-medium text-gray-900 dark:text-gray-100">
                        {update.university_name} &middot; {update.program_name}
                      </h3>
                      {update.previous_value && update.new_value && (
                        <p className="mt-1 text-xs text-gray-500 dark:text-gray-400">
                          <span className="line-through">
                            {update.previous_value}
                          </span>{" "}
                          &rarr; {update.new_value}
                        </p>
                      )}
                    </div>
                    <time
                      dateTime={update.timestamp}
                      className="shrink-0 text-xs text-gray-400 dark:text-gray-500"
                    >
                      {new Date(update.timestamp).toLocaleDateString(
                        undefined,
                        {
                          year: "numeric",
                          month: "short",
                          day: "numeric",
                          hour: "2-digit",
                          minute: "2-digit",
                        }
                      )}
                    </time>
                  </div>
                </article>
              ))}
            </div>

            {hasMoreUpdates && (
              <div className="mt-6 flex justify-center">
                <button
                  onClick={() => loadUpdates(updatesOffset, true)}
                  disabled={updatesLoading}
                  className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-700 disabled:opacity-50 dark:bg-blue-500 dark:hover:bg-blue-600"
                >
                  {updatesLoading ? "Loading..." : "Load More"}
                </button>
              </div>
            )}

            {updatesLoading && updates.length === 0 && (
              <div className="flex justify-center py-8">
                <div className="h-6 w-6 animate-spin rounded-full border-2 border-blue-600 border-t-transparent" />
              </div>
            )}
          </section>
        )}
      </div>
    </div>
  );
}
