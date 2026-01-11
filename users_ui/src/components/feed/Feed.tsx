"use client";

import { useQuery } from "@tanstack/react-query";
import { feedApi, engagementApi } from "@/lib/api";
import { PostCard } from "./PostCard";
import { LoadingSpinner } from "../ui/LoadingSpinner";
import { useState } from "react";

export function Feed() {
    const [page, setPage] = useState(1);

    const { data, isLoading, error } = useQuery({
        queryKey: ["feed", page],
        queryFn: () => feedApi.getFeed({ page, page_size: 10 }),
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
            </div>

            {data.items.map((post) => (
                <PostCard
                    key={post.post_id}
                    post={post}
                    onView={handlePostView}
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
