"use client";

import Link from "next/link";
import { formatDistanceToNow } from "date-fns";
import {
    Heart,
    MessageCircle,
    Eye,
    Share2,
    MapPin,
    TrendingUp,
} from "lucide-react";
import { FeedPost } from "@/types";
import { WILAYAS } from "@/types";
import { useEffect, useRef } from "react";
import { useInView } from "react-intersection-observer";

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
                <Link href={`/posts/${post.post_id}`}>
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
                        <button className="flex items-center space-x-2 text-gray-500 dark:text-gray-400 hover:text-red-500 transition">
                            <Heart className="w-5 h-5" />
                            <span className="text-sm">
                                {post.metrics?.upvotes || 0}
                            </span>
                        </button>

                        <Link
                            href={`/posts/${post.post_id}#comments`}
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

                    <button className="text-gray-500 dark:text-gray-400 hover:text-primary-500 transition">
                        <Share2 className="w-5 h-5" />
                    </button>
                </div>
            </div>
        </article>
    );
}
