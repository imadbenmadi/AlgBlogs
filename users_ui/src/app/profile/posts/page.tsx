"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { engagementApi, feedApi } from "@/lib/api";
import { PostCard } from "@/components/feed/PostCard";

function base64UrlDecode(input: string): string {
    const normalized = input.replace(/-/g, "+").replace(/_/g, "/");
    const padded = normalized + "===".slice((normalized.length + 3) % 4);
    return atob(padded);
}

function getUserIdFromToken(): string | null {
    try {
        const token =
            typeof window !== "undefined"
                ? localStorage.getItem("auth_token")
                : null;
        if (!token) return null;

        const parts = token.split(".");
        if (parts.length !== 3) return null;
        const payload = JSON.parse(base64UrlDecode(parts[1]));
        return payload?.sub ? String(payload.sub) : null;
    } catch {
        return null;
    }
}

export default function MyPostsPage() {
    const [page, setPage] = useState(1);
    const userId = useMemo(() => getUserIdFromToken(), []);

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

    const { data, isLoading, isError } = useQuery({
        queryKey: ["my-posts", userId, page],
        enabled: !!userId,
        queryFn: () =>
            feedApi.getFeed({
                page,
                page_size: 10,
                user_id: userId!,
            }),
    });

    return (
        <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
            <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
                <div className="flex items-center justify-between gap-4">
                    <div>
                        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
                            My Posts
                        </h1>
                        <p className="mt-1 text-gray-600 dark:text-gray-400">
                            Posts authored by your account.
                        </p>
                    </div>

                    <Link
                        href="/profile"
                        className="text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Back to Profile
                    </Link>
                </div>

                {!userId ? (
                    <div className="mt-6 bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
                        <p className="text-gray-600 dark:text-gray-400">
                            You need to be logged in to see your posts.
                        </p>
                    </div>
                ) : (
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
                                    Failed to load your posts.
                                </p>
                            </div>
                        ) : (data?.items?.length || 0) === 0 ? (
                            <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
                                <p className="text-gray-600 dark:text-gray-400">
                                    No posts yet.
                                </p>
                            </div>
                        ) : (
                            <>
                                {data!.items.map((post) => (
                                    <PostCard
                                        key={post.post_id}
                                        post={post}
                                        onView={handlePostView}
                                        surface="profile_posts"
                                    />
                                ))}

                                {data!.has_more ? (
                                    <div className="flex justify-center pt-4">
                                        <button
                                            onClick={() =>
                                                setPage((p) => p + 1)
                                            }
                                            className="px-6 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition"
                                        >
                                            Load More
                                        </button>
                                    </div>
                                ) : null}
                            </>
                        )}
                    </div>
                )}
            </div>
        </div>
    );
}
