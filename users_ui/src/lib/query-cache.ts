/**
 * Helpers to optimistically update post metrics (views, upvotes, comments)
 * across *all* React Query caches that might hold a copy of a given post.
 */

import type { QueryClient } from "@tanstack/react-query";

export interface PostMetrics {
    views: number;
    upvotes: number;
    comments: number;
}

type MetricsUpdater = (current: PostMetrics) => PostMetrics;

function applyToPost(post: any, updater: MetricsUpdater): any {
    if (!post || typeof post !== "object" || post.post_id === undefined) {
        return post;
    }
    return {
        ...post,
        metrics: updater({
            views: post.metrics?.views ?? 0,
            upvotes: post.metrics?.upvotes ?? 0,
            comments: post.metrics?.comments ?? 0,
        }),
    };
}

function applyToData(data: any, postId: string, updater: MetricsUpdater): any {
    if (!data) return data;

    // Paginated response: { items: Post[], ... }
    if (Array.isArray(data.items)) {
        return {
            ...data,
            items: data.items.map((p: any) =>
                p?.post_id === postId ? applyToPost(p, updater) : p
            ),
        };
    }

    // Plain array
    if (Array.isArray(data)) {
        return data.map((p: any) =>
            p?.post_id === postId ? applyToPost(p, updater) : p
        );
    }

    // Single post object
    if (data.post_id === postId) {
        return applyToPost(data, updater);
    }

    return data;
}

const QUERY_KEYS = ["post", "feed", "explore", "topic", "saved", "my-posts"];

export function updatePostMetricsEverywhere(
    queryClient: QueryClient,
    postId: string,
    updater: MetricsUpdater
): void {
    // Update single-post cache
    queryClient.setQueryData(["post", postId], (old: any) =>
        applyToData(old, postId, updater)
    );

    // Update list caches
    for (const key of QUERY_KEYS) {
        queryClient.setQueriesData({ queryKey: [key] }, (old: any) =>
            applyToData(old, postId, updater)
        );
    }
}
