"use client";

import Link from "next/link";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { engagementApi, feedApi } from "@/lib/api";
import { PostCard } from "@/components/feed/PostCard";

export default function TopicPage({ params }: { params: { topicId: string } }) {
    const [page, setPage] = useState(1);

    const { data, isLoading, isError } = useQuery({
        queryKey: ["topic", params.topicId, page],
        queryFn: () =>
            feedApi.getFeed({
                page,
                page_size: 10,
                topic_id: params.topicId,
            }),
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
                        Topic: {params.topicId}
                    </h1>
                    <Link
                        href="/trending"
                        className="text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Back to Trending
                    </Link>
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
                                Failed to load topic posts.
                            </p>
                        </div>
                    ) : (data?.items?.length || 0) === 0 ? (
                        <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
                            <p className="text-gray-600 dark:text-gray-400">
                                No posts for this topic yet.
                            </p>
                        </div>
                    ) : (
                        <>
                            {data!.items.map((post) => (
                                <PostCard
                                    key={post.post_id}
                                    post={post}
                                    onView={handlePostView}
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
