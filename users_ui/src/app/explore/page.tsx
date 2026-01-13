"use client";

import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { engagementApi, feedApi, trendsApi } from "@/lib/api";
import { PostCard } from "@/components/feed/PostCard";
import { WILAYAS } from "@/types";
import {
    clearFeedFilters,
    loadFeedFilters,
    saveFeedFilters,
} from "@/lib/feed-filters";

function useDebouncedValue<T>(value: T, delayMs: number): T {
    const [debounced, setDebounced] = useState(value);
    useEffect(() => {
        const handle = setTimeout(() => setDebounced(value), delayMs);
        return () => clearTimeout(handle);
    }, [value, delayMs]);
    return debounced;
}

export default function ExplorePage() {
    const initial = useMemo(() => loadFeedFilters(), []);
    const [q, setQ] = useState(initial.q || "");
    const [wilayaId, setWilayaId] = useState<string>(
        initial.wilaya_id ? String(initial.wilaya_id) : ""
    );
    const [topicId, setTopicId] = useState(initial.topic_id || "");
    const [page, setPage] = useState(1);

    const debouncedQ = useDebouncedValue(q, 300);

    const params = useMemo(() => {
        return {
            page,
            page_size: 10,
            q: debouncedQ.trim() ? debouncedQ.trim() : undefined,
            wilaya_id: wilayaId ? Number(wilayaId) : undefined,
            topic_id: topicId.trim() ? topicId.trim() : undefined,
        };
    }, [page, debouncedQ, wilayaId, topicId]);

    // Persist filters so they can be reused by the main feed (recommendation context)
    useEffect(() => {
        saveFeedFilters({
            q,
            wilaya_id: wilayaId ? Number(wilayaId) : undefined,
            topic_id: topicId,
        });
    }, [q, wilayaId, topicId]);

    const trendsParams = useMemo(() => {
        return {
            wilaya_id: wilayaId ? Number(wilayaId) : undefined,
            limit: 50,
        };
    }, [wilayaId]);

    const { data: trendingTopics } = useQuery({
        queryKey: ["explore_trends", trendsParams],
        queryFn: () => trendsApi.getTrending(trendsParams),
        staleTime: 60_000,
    });

    const topicSuggestions = useMemo(() => {
        const set = new Set<string>();
        for (const t of trendingTopics || []) {
            if (t?.topic_id) set.add(String(t.topic_id));
            if (t?.topic_name) set.add(String(t.topic_name));
        }
        return Array.from(set).slice(0, 50);
    }, [trendingTopics]);

    const { data, isLoading, isError } = useQuery({
        queryKey: ["explore", params],
        queryFn: () => feedApi.getFeed(params),
    });

    const handlePostView = async (postId: string) => {
        try {
            if (typeof window !== "undefined") {
                const token = localStorage.getItem("auth_token");
                if (!token) return;
            }
            await engagementApi.trackView(postId);
        } catch {
            // best-effort
        }
    };

    return (
        <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
            <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
                <div className="flex items-center justify-between gap-4">
                    <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
                        Explore
                    </h1>
                </div>

                <div className="mt-6 bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-4">
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                        <input
                            value={q}
                            onChange={(e) => {
                                setQ(e.target.value);
                                setPage(1);
                            }}
                            placeholder="Search posts (title/body)…"
                            className="md:col-span-2 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                        />
                        <select
                            value={wilayaId}
                            onChange={(e) => {
                                setWilayaId(e.target.value);
                                setPage(1);
                            }}
                            className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                        >
                            <option value="">All Wilayas</option>
                            {Object.entries(WILAYAS).map(([id, name]) => (
                                <option key={id} value={id}>
                                    {id}. {name}
                                </option>
                            ))}
                        </select>
                        <input
                            value={topicId}
                            onChange={(e) => {
                                setTopicId(e.target.value);
                                setPage(1);
                            }}
                            placeholder="Topic (e.g. sports, politics…)"
                            list="topic-suggestions"
                            className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                        />
                        <datalist id="topic-suggestions">
                            {topicSuggestions.map((v) => (
                                <option key={v} value={v} />
                            ))}
                        </datalist>
                    </div>

                    <div className="mt-3 flex justify-end">
                        <button
                            onClick={() => {
                                setQ("");
                                setWilayaId("");
                                setTopicId("");
                                setPage(1);
                                clearFeedFilters();
                            }}
                            className="text-sm text-gray-600 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white"
                        >
                            Clear filters
                        </button>
                    </div>
                </div>

                <div className="mt-6 space-y-6">
                    {isLoading ? (
                        <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
                            <p className="text-gray-600 dark:text-gray-400">
                                Loading…
                            </p>
                        </div>
                    ) : isError ? (
                        <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-xl p-6">
                            <p className="text-red-700 dark:text-red-300">
                                Failed to load explore results.
                            </p>
                        </div>
                    ) : (data?.items?.length || 0) === 0 ? (
                        <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
                            <p className="text-gray-600 dark:text-gray-400">
                                No posts found.
                            </p>
                        </div>
                    ) : (
                        <>
                            {data!.items.map((post) => (
                                <PostCard
                                    key={post.post_id}
                                    post={post}
                                    onView={handlePostView}
                                    surface="explore"
                                    trackingContext={{
                                        q,
                                        wilaya_id: wilayaId || undefined,
                                        topic_id: topicId || undefined,
                                    }}
                                />
                            ))}

                            {data!.has_more ? (
                                <div className="flex justify-center pt-4">
                                    <button
                                        onClick={() => setPage((p) => p + 1)}
                                        className="px-6 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition"
                                    >
                                        Load More
                                    </button>
                                </div>
                            ) : null}
                        </>
                    )}
                </div>
            </div>
        </div>
    );
}
