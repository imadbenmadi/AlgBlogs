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
} from "lucide-react";
import { FeedPost } from "@/types";
import { WILAYAS } from "@/types";
import { useEffect, useMemo, useRef, useState } from "react";
import { useInView } from "react-intersection-observer";
import { engagementApi } from "@/lib/api";

interface PostCardProps {
    post: FeedPost;
    onView: (postId: string) => void;
}

export function PostCard({ post, onView }: PostCardProps) {
    const { ref, inView } = useInView({
        threshold: 0.5,
        triggerOnce: true,
    });

    const viewTracked = useRef(false);

    useEffect(() => {
        if (inView && !viewTracked.current) {
            onView(post.post_id);
            viewTracked.current = true;
        }
    }, [inView, post.post_id, onView]);

    const wilayaName = WILAYAS[post.wilaya_id] || "Unknown";
    const timeAgo = formatDistanceToNow(new Date(post.created_at), {
        addSuffix: true,
    });

    const [localUpvotes, setLocalUpvotes] = useState<number | null>(null);
    const [actionError, setActionError] = useState<string | null>(null);

    const displayedUpvotes = useMemo(() => {
        if (localUpvotes != null) return localUpvotes;
        return post.metrics?.upvotes || 0;
    }, [localUpvotes, post.metrics?.upvotes]);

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
        } catch (e: any) {
            setActionError(e?.response?.data?.detail || "Failed to downvote");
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
                </div>

                {/* Content */}
                <Link href={`/posts/${encodeURIComponent(post.post_id)}`}>
                    <h3 className="text-xl font-bold text-gray-900 dark:text-white mb-2 hover:text-primary-500 transition">
                        {post.title}
                    </h3>
                    <p className="text-gray-600 dark:text-gray-300 line-clamp-3 mb-4">
                        {post.body}
                    </p>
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
