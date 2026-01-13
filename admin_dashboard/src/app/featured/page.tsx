"use client";

import { useMemo, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";

type FeaturedPostItem = {
    post_id: string;
    featured_at: string;
    featured_by?: string | null;
    title?: string | null;
    topic_id?: string | null;
    wilaya_id?: number | null;
    created_at?: string | null;
};

export default function FeaturedPostsPage() {
    const [postId, setPostId] = useState("");

    const featuredQuery = useQuery({
        queryKey: ["featured-posts"],
        queryFn: async () => {
            const res = await adminApi.get("/admin/featured-posts");
            return res.data as FeaturedPostItem[];
        },
        refetchInterval: 30000,
    });

    const addMutation = useMutation({
        mutationFn: async () => {
            const body = { post_id: postId.trim() };
            const res = await adminApi.post("/admin/featured-posts", body);
            return res.data as FeaturedPostItem;
        },
        onSuccess: () => {
            setPostId("");
            featuredQuery.refetch();
        },
    });

    const removeMutation = useMutation({
        mutationFn: async (pid: string) => {
            await adminApi.delete(
                `/admin/featured-posts/${encodeURIComponent(pid)}`
            );
        },
        onSuccess: () => featuredQuery.refetch(),
    });

    const sorted = useMemo(() => {
        const items = [...(featuredQuery.data || [])];
        items.sort((a, b) =>
            String(b.featured_at || "").localeCompare(
                String(a.featured_at || "")
            )
        );
        return items;
    }, [featuredQuery.data]);

    return (
        <div className="p-8 space-y-6">
            <div>
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                    Featured Posts
                </h1>
                <p className="text-gray-600 dark:text-gray-400 mt-2">
                    Admin-curated posts pinned/boosted in the feed (similar to
                    manual trend influence).
                </p>
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                    Feature a post
                </h2>
                <p className="mt-1 text-sm text-gray-600 dark:text-gray-400">
                    Paste a post_id from the Posts table or a post URL.
                </p>

                <div className="mt-4 grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
                    <div className="md:col-span-2">
                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                            Post ID
                        </label>
                        <input
                            value={postId}
                            onChange={(e) => setPostId(e.target.value)}
                            placeholder="e.g. 123e4567-e89b-12d3-a456-426614174000"
                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                        />
                    </div>
                    <button
                        onClick={() => addMutation.mutate()}
                        disabled={addMutation.isPending || !postId.trim()}
                        className="rounded-lg bg-yellow-600 px-4 py-2 text-white font-medium hover:bg-yellow-700 transition disabled:opacity-60"
                    >
                        {addMutation.isPending ? "Featuring..." : "Feature"}
                    </button>
                </div>

                {addMutation.isError ? (
                    <div className="mt-4 rounded-lg border border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-900/20 p-3 text-sm text-red-700 dark:text-red-300">
                        {(addMutation.error as any)?.response?.data?.detail ||
                            "Failed to feature post"}
                    </div>
                ) : null}
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <div className="flex items-center justify-between">
                    <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                        Currently Featured
                    </h2>
                    <button
                        onClick={() => featuredQuery.refetch()}
                        className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Refresh
                    </button>
                </div>

                {featuredQuery.isLoading ? (
                    <p className="mt-4 text-gray-600 dark:text-gray-400">
                        Loading...
                    </p>
                ) : featuredQuery.isError ? (
                    <p className="mt-4 text-red-600">
                        Failed to load featured posts.
                    </p>
                ) : sorted.length === 0 ? (
                    <p className="mt-4 text-gray-600 dark:text-gray-400">
                        No featured posts yet.
                    </p>
                ) : (
                    <div className="mt-4 overflow-x-auto">
                        <table className="min-w-full text-sm">
                            <thead>
                                <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                                    <th className="py-2 pr-4">Title</th>
                                    <th className="py-2 pr-4">Post ID</th>
                                    <th className="py-2 pr-4">Topic</th>
                                    <th className="py-2 pr-4">Wilaya</th>
                                    <th className="py-2 pr-4">Featured At</th>
                                    <th className="py-2 pr-4">Featured By</th>
                                    <th className="py-2 pr-4"></th>
                                </tr>
                            </thead>
                            <tbody className="text-gray-900 dark:text-white">
                                {sorted.map((p) => (
                                    <tr
                                        key={p.post_id}
                                        className="border-b border-gray-100 dark:border-gray-700/60"
                                    >
                                        <td className="py-2 pr-4">
                                            {p.title || "(unknown title)"}
                                        </td>
                                        <td className="py-2 pr-4 font-mono text-xs">
                                            {p.post_id}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {p.topic_id ?? "—"}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {p.wilaya_id ?? "—"}
                                        </td>
                                        <td className="py-2 pr-4 text-xs text-gray-700 dark:text-gray-300">
                                            {p.featured_at
                                                ? new Date(
                                                      p.featured_at
                                                  ).toLocaleString()
                                                : "—"}
                                        </td>
                                        <td className="py-2 pr-4 text-xs text-gray-700 dark:text-gray-300">
                                            {p.featured_by ?? "—"}
                                        </td>
                                        <td className="py-2 pr-4">
                                            <button
                                                onClick={() =>
                                                    removeMutation.mutate(
                                                        p.post_id
                                                    )
                                                }
                                                disabled={
                                                    removeMutation.isPending
                                                }
                                                className="text-sm text-red-600 hover:text-red-700"
                                            >
                                                Remove
                                            </button>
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
