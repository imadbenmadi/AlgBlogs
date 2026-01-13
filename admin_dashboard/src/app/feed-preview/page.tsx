"use client";

import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";

type FeedItem = {
    post_id: string;
    user_id: string;
    title: string;
    body: string;
    created_at: string;
    wilaya_id: number;
    topic_id: string;
    language: string;
    feed_score: number;
    reason_codes: string[];
    moderation_decision?: string | null;
    is_sensitive?: boolean;
    should_blur?: boolean;
    sensitive_label?: string | null;
    emotion_scores?: {
        anger: number;
        joy: number;
        fear: number;
        sadness: number;
        neutral: number;
    };
    metrics?: {
        views: number;
        upvotes: number;
        comments: number;
    };
};

type PaginatedResponse<T> = {
    items: T[];
    total: number;
    page: number;
    page_size: number;
    has_more: boolean;
};

export default function FeedPreviewPage() {
    const [wilayaId, setWilayaId] = useState<string>("");
    const [topicId, setTopicId] = useState<string>("");
    const [q, setQ] = useState<string>("");

    const params = useMemo(() => {
        const w = wilayaId.trim();
        const t = topicId.trim();
        const qq = q.trim();
        return {
            page: 1,
            page_size: 50,
            wilaya_id: w ? Number(w) : undefined,
            topic_id: t || undefined,
            q: qq || undefined,
        };
    }, [wilayaId, topicId, q]);

    const feedQuery = useQuery({
        queryKey: ["admin", "feed-preview", params],
        queryFn: async () => {
            const res = await adminApi.get<PaginatedResponse<FeedItem>>(
                "/feed",
                { params }
            );
            return res.data;
        },
        retry: false,
        refetchInterval: 30000,
    });

    return (
        <div className="p-8 space-y-6">
            <div>
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                    Feed Preview
                </h1>
                <p className="text-gray-600 dark:text-gray-400 mt-2">
                    View the API-ranked feed (score + reason codes +
                    safety/emotion metadata).
                </p>
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
                    <div>
                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                            Wilaya
                        </label>
                        <input
                            value={wilayaId}
                            onChange={(e) => setWilayaId(e.target.value)}
                            placeholder="optional"
                            inputMode="numeric"
                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-gray-900 dark:text-white"
                        />
                    </div>
                    <div>
                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                            Topic
                        </label>
                        <input
                            value={topicId}
                            onChange={(e) => setTopicId(e.target.value)}
                            placeholder="e.g. politics"
                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-gray-900 dark:text-white"
                        />
                    </div>
                    <div className="md:col-span-2">
                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                            Search
                        </label>
                        <input
                            value={q}
                            onChange={(e) => setQ(e.target.value)}
                            placeholder="title/body contains…"
                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-gray-900 dark:text-white"
                        />
                    </div>
                </div>

                <div className="mt-4 flex items-center justify-between text-sm text-gray-600 dark:text-gray-400">
                    <div>
                        Total: {feedQuery.data?.total ?? "—"}
                        {feedQuery.data ? (
                            <span>
                                {" "}
                                · Showing {feedQuery.data.items.length}{" "}
                                (page_size {feedQuery.data.page_size})
                            </span>
                        ) : null}
                    </div>
                    <button
                        onClick={() => feedQuery.refetch()}
                        className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Refresh
                    </button>
                </div>

                {feedQuery.isLoading ? (
                    <p className="mt-4 text-gray-600 dark:text-gray-400">
                        Loading…
                    </p>
                ) : feedQuery.isError ? (
                    <p className="mt-4 text-red-600">
                        Failed to load feed preview.
                    </p>
                ) : (
                    <div className="mt-4 overflow-x-auto">
                        <table className="min-w-full text-sm">
                            <thead>
                                <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                                    <th className="py-2 pr-4">Title</th>
                                    <th className="py-2 pr-4">Topic</th>
                                    <th className="py-2 pr-4">Wilaya</th>
                                    <th className="py-2 pr-4">Score</th>
                                    <th className="py-2 pr-4">Safety</th>
                                    <th className="py-2 pr-4">Reasons</th>
                                </tr>
                            </thead>
                            <tbody className="text-gray-800 dark:text-gray-200">
                                {(feedQuery.data?.items || []).map((p) => (
                                    <tr
                                        key={p.post_id}
                                        className="border-b border-gray-200 dark:border-gray-700"
                                    >
                                        <td className="py-2 pr-4 font-medium max-w-[520px] truncate">
                                            {p.title}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {p.topic_id}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {p.wilaya_id}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {Number(p.feed_score || 0).toFixed(
                                                3
                                            )}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {p.moderation_decision || "—"}
                                            {p.is_sensitive ? (
                                                <span className="ml-2 text-xs text-yellow-700 dark:text-yellow-300">
                                                    sensitive
                                                </span>
                                            ) : null}
                                            {p.should_blur ? (
                                                <span className="ml-2 text-xs text-orange-700 dark:text-orange-300">
                                                    blur
                                                </span>
                                            ) : null}
                                        </td>
                                        <td className="py-2 pr-4 max-w-[520px] truncate text-gray-600 dark:text-gray-400">
                                            {(p.reason_codes || []).join(", ")}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>
        </div>
    );
}
