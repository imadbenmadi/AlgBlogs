"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { feedApi, engagementApi } from "@/lib/api";
import { PostCard } from "./PostCard";
import { LoadingSpinner } from "../ui/LoadingSpinner";
import { useEffect, useState } from "react";
import {
    clearFeedFilters,
    loadFeedFilters,
    saveFeedFilters,
} from "@/lib/feed-filters";
import { trackEvent } from "@/lib/analytics";

export function Feed() {
    const [page, setPage] = useState(1);
    const [filters, setFilters] = useState(() => loadFeedFilters());

    useEffect(() => {
        saveFeedFilters(filters);
    }, [filters]);

    const { data, isLoading, error } = useQuery({
        queryKey: ["feed", page, filters],
        queryFn: () =>
            feedApi.getFeed({
                page,
                page_size: 10,
                q: filters.q,
                wilaya_id: filters.wilaya_id,
                topic_id: filters.topic_id,
                sort: filters.sort,
                time_window: filters.time_window,
            }),
        staleTime: 10_000,
        refetchOnWindowFocus: false,
        placeholderData: keepPreviousData,
    });

    const handlePostView = async (postId: string) => {
        try {
            // Do not trigger auth redirects for anonymous browsing.
            if (typeof window !== "undefined") {
                const token = localStorage.getItem("auth_token");
                if (!token) return;
            }
            await engagementApi.trackView(postId);
        } catch (error) {
            console.error("Failed to track view:", error);
        }
    };

    if (isLoading) {
        return (
            <div className="flex justify-center items-center py-12">
                <LoadingSpinner />
            </div>
        );
    }

    if (error) {
        return (
            <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-6 text-center">
                <p className="text-red-600 dark:text-red-400">
                    Failed to load feed. Please try again later.
                </p>
            </div>
        );
    }

    if (!data?.items || data.items.length === 0) {
        return (
            <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-12 text-center">
                <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
                    No posts yet
                </h3>
                <p className="text-gray-600 dark:text-gray-400">
                    Be the first to create a post!
                </p>
            </div>
        );
    }

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between mb-6">
                <h2 className="text-2xl font-bold text-gray-900 dark:text-white">
                    Your Feed
                </h2>
                <div className="flex items-center gap-3">
                    <select
                        value={filters.sort || "hot"}
                        onChange={(e) => {
                            const next = (e.target.value as any) || "hot";
                            const prev = filters.sort || "hot";
                            setFilters((f) => ({
                                ...f,
                                sort: next,
                            }));
                            setPage(1);

                            trackEvent({
                                event_name: "feed_sort_changed",
                                surface: "feed",
                                properties: { prev, next },
                            });
                        }}
                        className="rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm text-gray-900 dark:text-white"
                        title="Sort"
                    >
                        <option value="hot">Hot</option>
                        <option value="new">New</option>
                        <option value="top">Top</option>
                    </select>

                    <select
                        value={filters.time_window || "week"}
                        onChange={(e) => {
                            const next = (e.target.value as any) || "week";
                            const prev = filters.time_window || "week";
                            setFilters((f) => ({
                                ...f,
                                time_window: next,
                            }));
                            setPage(1);

                            trackEvent({
                                event_name: "feed_time_window_changed",
                                surface: "feed",
                                properties: { prev, next },
                            });
                        }}
                        className="rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm text-gray-900 dark:text-white"
                        title="Time window"
                    >
                        <option value="hour">1h</option>
                        <option value="day">24h</option>
                        <option value="week">7d</option>
                        <option value="month">30d</option>
                        <option value="year">1y</option>
                        <option value="all">All</option>
                    </select>

                    {(filters.q || filters.wilaya_id || filters.topic_id) && (
                        <button
                            onClick={() => {
                                clearFeedFilters();
                                setFilters({
                                    sort: filters.sort,
                                    time_window: filters.time_window,
                                });
                                setPage(1);
                            }}
                            className="text-sm text-gray-600 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white"
                            title="Clear search/filters"
                        >
                            Clear filters
                        </button>
                    )}
                </div>
            </div>

            {data.items.map((post, idx) => (
                <PostCard
                    key={post.post_id}
                    post={post}
                    position={(page - 1) * 10 + idx}
                    onView={handlePostView}
                    surface="feed"
                    trackingContext={{
                        sort: filters.sort || "hot",
                        time_window: filters.time_window || "week",
                    }}
                />
            ))}

            {/* Pagination */}
            {data.has_more && (
                <div className="flex justify-center pt-6">
                    <button
                        onClick={() => setPage(page + 1)}
                        className="px-6 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition"
                    >
                        Load More
                    </button>
                </div>
            )}
        </div>
    );
}
