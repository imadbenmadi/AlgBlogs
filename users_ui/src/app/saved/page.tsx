"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { postsApi, engagementApi } from "@/lib/api";
import { PostCard } from "@/components/feed/PostCard";
import { LoadingSpinner } from "@/components/ui/LoadingSpinner";
import { trackEvent } from "@/lib/analytics";

export default function SavedPostsPage() {
    const [page, setPage] = useState(1);

    useEffect(() => {
        trackEvent({ event_name: "page_view", surface: "saved" });
    }, []);

    const savedQuery = useQuery({
        queryKey: ["saved", page],
        queryFn: () => postsApi.getSavedPosts({ page, page_size: 10 }),
        staleTime: 10_000,
        placeholderData: keepPreviousData,
        retry: false,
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

    if (savedQuery.isLoading) {
        return (
            <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
                <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-10 flex justify-center">
                    <LoadingSpinner />
                </div>
            </div>
        );
    }

    if (savedQuery.isError) {
        return (
            <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
                <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
                    <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
                        Saved
                    </h1>
                    <p className="mt-4 text-red-600">
                        Failed to load saved posts.
                    </p>
                    <Link
                        href="/"
                        className="inline-flex mt-6 text-primary-500 hover:text-primary-600"
                    >
                        Back to feed
                    </Link>
                </div>
            </div>
        );
    }

    const data = savedQuery.data;

    return (
        <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
                <div className="flex items-center justify-between">
                    <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                        Saved Posts
                    </h1>
                    <Link
                        href="/"
                        className="text-sm text-gray-600 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white"
                    >
                        Back to feed
                    </Link>
                </div>

                {!data?.items || data.items.length === 0 ? (
                    <div className="mt-8 bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-10 text-center">
                        <p className="text-gray-700 dark:text-gray-300">
                            No saved posts yet.
                        </p>
                        <p className="mt-2 text-sm text-gray-600 dark:text-gray-400">
                            Tap the bookmark icon on a post to save it.
                        </p>
                    </div>
                ) : (
                    <div className="mt-8 space-y-6">
                        {data.items.map((post, idx) => (
                            <PostCard
                                key={post.post_id}
                                post={post}
                                position={(page - 1) * 10 + idx}
                                onView={handlePostView}
                                surface="saved"
                            />
                        ))}

                        {data.has_more ? (
                            <div className="flex justify-center pt-6">
                                <button
                                    onClick={() => setPage(page + 1)}
                                    className="px-6 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition"
                                >
                                    Load More
                                </button>
                            </div>
                        ) : null}
                    </div>
                )}
            </div>
        </div>
    );
}
