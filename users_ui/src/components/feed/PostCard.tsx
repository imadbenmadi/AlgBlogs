"use client";

import Link from "next/link";
import { formatDistanceToNow } from "date-fns";
import {
    Heart,
    ThumbsDown,
    MessageCircle,
    Eye,
    Share2,
    Flag,
    MapPin,
    TrendingUp,
    Bookmark,
    Star,
} from "lucide-react";
import { FeedPost } from "@/types";
import { WILAYAS } from "@/types";
import { useEffect, useMemo, useRef, useState } from "react";
import { useInView } from "react-intersection-observer";
import { engagementApi } from "@/lib/api";
import { postsApi } from "@/lib/api";
import { useQueryClient } from "@tanstack/react-query";
import { updatePostMetricsEverywhere } from "@/lib/query-cache";
import { htmlToPlainText } from "@/lib/text";
import { trackEvent } from "@/lib/analytics";

interface PostCardProps {
    post: FeedPost;
    onView: (postId: string) => void;
    position?: number;
    surface?: string;
    trackingContext?: Record<string, any>;
}

export function PostCard({
    post,
    onView,
    position,
    surface = "feed",
    trackingContext,
}: PostCardProps) {
    const queryClient = useQueryClient();
    const { ref, inView } = useInView({
        threshold: 0.5,
        triggerOnce: true,
    });

    const viewTracked = useRef(false);

    useEffect(() => {
        if (inView && !viewTracked.current) {
            onView(post.post_id);
            trackEvent({
                event_name: "feed_item_impression",
                surface,
                post_id: post.post_id,
                topic_id: post.topic_id,
                position,
                ranking_reason: post.ranking_reason,
                properties: {
                    reason_codes: post.reason_codes || [],
                    feed_score: post.feed_score,
                    ranker_variant: post.ranker_variant,
                    is_exploration: post.is_exploration,
                    score_components: post.score_components,
                    ...(trackingContext || {}),
                },
            });
            viewTracked.current = true;
        }
    }, [
        inView,
        onView,
        post.post_id,
        post.reason_codes,
        post.feed_score,
        post.ranking_reason,
        post.ranker_variant,
        post.is_exploration,
        post.score_components,
        post.topic_id,
        position,
        surface,
        trackingContext,
    ]);

    const wilayaName = WILAYAS[post.wilaya_id] || "Unknown";
    const timeAgo = formatDistanceToNow(new Date(post.created_at), {
        addSuffix: true,
    });

    const isFeatured = useMemo(() => {
        return Array.isArray(post.reason_codes)
            ? post.reason_codes.includes("featured:admin")
            : false;
    }, [post.reason_codes]);

    const [localUpvotes, setLocalUpvotes] = useState<number | null>(null);
    const [actionError, setActionError] = useState<string | null>(null);
    const [revealSensitive, setRevealSensitive] = useState(false);
    const [localSaved, setLocalSaved] = useState<boolean | null>(null);

    const displayedUpvotes = useMemo(() => {
        if (localUpvotes != null) return localUpvotes;
        return post.metrics?.upvotes || 0;
    }, [localUpvotes, post.metrics?.upvotes]);

    const displayedSaved = useMemo(() => {
        if (localSaved != null) return localSaved;
        return !!post.is_saved;
    }, [localSaved, post.is_saved]);

    const requireAuthOrRedirect = (): boolean => {
        if (typeof window === "undefined") return false;
        const token = localStorage.getItem("auth_token");
        if (token) return true;
        const next = window.location.pathname + window.location.search;
        window.location.href = `/login?next=${encodeURIComponent(next)}`;
        return false;
    };

    const onUpvoteClick = async () => {
        setActionError(null);
        if (!requireAuthOrRedirect()) return;
        try {
            await engagementApi.upvote(post.post_id);
            setLocalUpvotes(displayedUpvotes + 1);
            updatePostMetricsEverywhere(queryClient, post.post_id, (m) => ({
                ...m,
                upvotes: m.upvotes + 1,
            }));
        } catch (e: any) {
            setActionError(e?.response?.data?.detail || "Failed to upvote");
        }
    };

    const onReportClick = async () => {
        setActionError(null);
        if (!requireAuthOrRedirect()) return;
        const reason =
            typeof window !== "undefined"
                ? window.prompt("Report reason?", "Inappropriate")
                : "Inappropriate";
        if (!reason) return;
        try {
            await engagementApi.report(post.post_id, reason);
        } catch (e: any) {
            setActionError(e?.response?.data?.detail || "Failed to report");
        }
    };

    const onDownvoteClick = async () => {
        setActionError(null);
        if (!requireAuthOrRedirect()) return;
        try {
            await engagementApi.downvote(post.post_id);
            // We don't show a downvote count yet, so just refresh cached post data.
            // This keeps detail pages / other lists consistent without a full reload.
            updatePostMetricsEverywhere(queryClient, post.post_id, (m) => m);
        } catch (e: any) {
            setActionError(e?.response?.data?.detail || "Failed to downvote");
        }
    };

    const updateSavedEverywhere = (postId: string, is_saved: boolean) => {
        const update = (old: any) => {
            if (!old) return old;
            if (Array.isArray(old)) {
                return old.map((p) =>
                    p?.post_id === postId ? { ...p, is_saved } : p
                );
            }
            if (typeof old === "object" && Array.isArray(old.items)) {
                return {
                    ...old,
                    items: old.items.map((p: any) =>
                        p?.post_id === postId ? { ...p, is_saved } : p
                    ),
                };
            }
            if (old?.post_id === postId) {
                return { ...old, is_saved };
            }
            return old;
        };

        queryClient.setQueryData(["post", postId], (old: any) => update(old));
        queryClient.setQueriesData({ queryKey: ["feed"] }, (old: any) =>
            update(old)
        );
        queryClient.setQueriesData({ queryKey: ["explore"] }, (old: any) =>
            update(old)
        );
        queryClient.setQueriesData({ queryKey: ["topic"] }, (old: any) =>
            update(old)
        );
        queryClient.setQueriesData({ queryKey: ["my-posts"] }, (old: any) =>
            update(old)
        );
        queryClient.setQueriesData({ queryKey: ["saved"] }, (old: any) =>
            update(old)
        );
    };

    const onSaveClick = async () => {
        setActionError(null);
        if (!requireAuthOrRedirect()) return;
        const next = !displayedSaved;
        setLocalSaved(next);
        updateSavedEverywhere(post.post_id, next);
        try {
            if (next) {
                await postsApi.savePost(post.post_id);
            } else {
                await postsApi.unsavePost(post.post_id);
            }
        } catch (e: any) {
            // revert
            setLocalSaved(!next);
            updateSavedEverywhere(post.post_id, !next);
            setActionError(
                e?.response?.data?.detail || "Failed to update save"
            );
        }
    };

    return (
        <article
            ref={ref}
            className="bg-white dark:bg-gray-800 rounded-lg shadow-sm hover:shadow-md transition-shadow border border-gray-200 dark:border-gray-700"
        >
            <div className="p-6">
                {/* Header */}
                <div className="flex items-start justify-between mb-4">
                    <div className="flex items-center space-x-3">
                        <div className="w-10 h-10 bg-gradient-to-br from-primary-400 to-secondary-400 rounded-full flex items-center justify-center">
                            <span className="text-white font-semibold">
                                {post.author?.username?.[0]?.toUpperCase() ||
                                    "U"}
                            </span>
                        </div>
                        <div>
                            <p className="font-semibold text-gray-900 dark:text-white">
                                {post.author?.username || "Anonymous"}
                            </p>
                            <div className="flex items-center space-x-2 text-sm text-gray-500 dark:text-gray-400">
                                <MapPin className="w-3 h-3" />
                                <span>{wilayaName}</span>
                                <span>•</span>
                                <span>{timeAgo}</span>
                            </div>
                        </div>
                    </div>

                    {post.trend_score && post.trend_score > 0.5 && (
                        <div className="flex items-center space-x-1 px-3 py-1 bg-orange-100 dark:bg-orange-900/30 text-orange-600 dark:text-orange-400 rounded-full text-sm">
                            <TrendingUp className="w-4 h-4" />
                            <span>Trending</span>
                        </div>
                    )}

                    {isFeatured && (
                        <div className="flex items-center space-x-1 px-3 py-1 bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 dark:text-yellow-300 rounded-full text-sm">
                            <Star className="w-4 h-4" />
                            <span>Featured</span>
                        </div>
                    )}
                </div>

                {/* Content */}
                <Link
                    href={`/posts/${encodeURIComponent(post.post_id)}`}
                    onClick={() => {
                        trackEvent({
                            event_name: "feed_item_click",
                            surface,
                            post_id: post.post_id,
                            topic_id: post.topic_id,
                            position,
                            ranking_reason: post.ranking_reason,
                            properties: {
                                reason_codes: post.reason_codes || [],
                                feed_score: post.feed_score,
                                ranker_variant: post.ranker_variant,
                                is_exploration: post.is_exploration,
                                score_components: post.score_components,
                                ...(trackingContext || {}),
                            },
                        });
                    }}
                >
                    <h3 className="text-xl font-bold text-gray-900 dark:text-white mb-2 hover:text-primary-500 transition">
                        {post.title}
                    </h3>
                    <div className="relative mb-4">
                        <p
                            className={`text-gray-600 dark:text-gray-300 line-clamp-3 ${
                                post.should_blur && !revealSensitive
                                    ? "blur-sm select-none"
                                    : ""
                            }`}
                        >
                            {htmlToPlainText(post.body, 280)}
                        </p>

                        {post.should_blur && !revealSensitive ? (
                            <button
                                type="button"
                                onClick={(e) => {
                                    e.preventDefault();
                                    e.stopPropagation();
                                    setRevealSensitive(true);
                                }}
                                className="absolute inset-0 flex items-center justify-center rounded-lg bg-black/10 dark:bg-black/30 text-gray-900 dark:text-white text-sm font-medium"
                                title="Sensitive content"
                            >
                                Sensitive content — click to view
                            </button>
                        ) : null}
                    </div>
                </Link>

                {/* Reason Codes */}
                {post.reason_codes && post.reason_codes.length > 0 && (
                    <div className="flex flex-wrap gap-2 mb-4">
                        {post.reason_codes.map((reason, idx) => (
                            <span
                                key={idx}
                                className="px-2 py-1 bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 text-xs rounded-full"
                            >
                                {reason}
                            </span>
                        ))}
                    </div>
                )}

                {/* Footer Actions */}
                <div className="flex items-center justify-between pt-4 border-t border-gray-200 dark:border-gray-700">
                    <div className="flex items-center space-x-6">
                        <button
                            onClick={onUpvoteClick}
                            className="flex items-center space-x-2 text-gray-500 dark:text-gray-400 hover:text-red-500 transition"
                        >
                            <Heart className="w-5 h-5" />
                            <span className="text-sm">{displayedUpvotes}</span>
                        </button>

                        <button
                            onClick={onDownvoteClick}
                            className="flex items-center space-x-2 text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-200 transition"
                            title="Downvote"
                        >
                            <ThumbsDown className="w-5 h-5" />
                        </button>

                        <Link
                            href={`/posts/${encodeURIComponent(
                                post.post_id
                            )}#comments`}
                            className="flex items-center space-x-2 text-gray-500 dark:text-gray-400 hover:text-primary-500 transition"
                        >
                            <MessageCircle className="w-5 h-5" />
                            <span className="text-sm">
                                {post.metrics?.comments || 0}
                            </span>
                        </Link>

                        <div className="flex items-center space-x-2 text-gray-500 dark:text-gray-400">
                            <Eye className="w-5 h-5" />
                            <span className="text-sm">
                                {post.metrics?.views || 0}
                            </span>
                        </div>
                    </div>

                    <div className="flex items-center gap-3">
                        <button
                            onClick={onSaveClick}
                            className={`transition ${
                                displayedSaved
                                    ? "text-primary-500"
                                    : "text-gray-500 dark:text-gray-400 hover:text-primary-500"
                            }`}
                            title={displayedSaved ? "Unsave" : "Save"}
                        >
                            <Bookmark className="w-5 h-5" />
                        </button>
                        <button
                            onClick={onReportClick}
                            className="text-gray-500 dark:text-gray-400 hover:text-red-500 transition"
                            title="Report"
                        >
                            <Flag className="w-5 h-5" />
                        </button>
                        <button
                            className="text-gray-500 dark:text-gray-400 hover:text-primary-500 transition"
                            title="Share"
                        >
                            <Share2 className="w-5 h-5" />
                        </button>
                    </div>
                </div>

                {actionError ? (
                    <div className="mt-3 text-sm text-red-600 dark:text-red-300">
                        {actionError}
                    </div>
                ) : null}
            </div>
        </article>
    );
}
