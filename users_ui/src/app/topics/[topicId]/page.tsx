"use client";

import Link from "next/link";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { engagementApi, feedApi, subscriptionsApi } from "@/lib/api";
import { PostCard } from "@/components/feed/PostCard";
import { trackEvent } from "@/lib/analytics";

export default function TopicPage({ params }: { params: { topicId: string } }) {
    const [page, setPage] = useState(1);
    const queryClient = useQueryClient();

    const requireAuthOrRedirect = (): boolean => {
        if (typeof window === "undefined") return false;
        const token = localStorage.getItem("auth_token");
        if (token) return true;
        const next = window.location.pathname + window.location.search;
        window.location.href = `/login?next=${encodeURIComponent(next)}`;
        return false;
    };

    const subsQuery = useQuery({
        queryKey: ["subscriptions"],
        queryFn: () => subscriptionsApi.list(),
        retry: false,
    });

    const isFollowing = (subsQuery.data?.items || []).some(
        (t) => t.topic_id === params.topicId
    );

    const toggleFollow = useMutation({
        mutationFn: async () => {
            if (!requireAuthOrRedirect()) return { success: false } as any;
            if (isFollowing) {
                const res = await subscriptionsApi.unfollow(params.topicId);
                trackEvent({
                    event_name: "topic_unfollowed",
                    surface: "topic_page",
                    topic_id: params.topicId,
                });
                return res;
            }
            const res = await subscriptionsApi.follow(params.topicId);
            trackEvent({
                event_name: "topic_followed",
                surface: "topic_page",
                topic_id: params.topicId,
            });
            return res;
        },
        onSuccess: async () => {
            await queryClient.invalidateQueries({
                queryKey: ["subscriptions"],
            });
            await queryClient.invalidateQueries({ queryKey: ["feed"] });
        },
    });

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
                    <div className="flex items-center gap-3">
                        <button
                            onClick={() => toggleFollow.mutate()}
                            className={`rounded-lg px-4 py-2 text-sm font-medium transition ${
                                isFollowing
                                    ? "bg-gray-200 dark:bg-gray-700 text-gray-900 dark:text-white hover:bg-gray-300 dark:hover:bg-gray-600"
                                    : "bg-primary-500 text-white hover:bg-primary-600"
                            }`}
                        >
                            {isFollowing ? "Following" : "Follow"}
                        </button>
                        <Link
                            href="/trending"
                            className="text-primary-500 hover:text-primary-600 font-medium"
                        >
                            Back to Trending
                        </Link>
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
                            {data!.items.map((post, idx) => (
                                <PostCard
                                    key={post.post_id}
                                    post={post}
                                    position={(page - 1) * 10 + idx}
                                    onView={handlePostView}
                                    surface="topic"
                                    trackingContext={{
                                        topic_id: params.topicId,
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
