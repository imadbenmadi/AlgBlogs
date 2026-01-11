"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { postsApi, engagementApi } from "@/lib/api";
import { useState } from "react";
import Link from "next/link";
import {
    ArrowLeft,
    MessageCircle,
    ThumbsUp,
    ThumbsDown,
    Flag,
} from "lucide-react";

export default function PostDetailPage({
    params,
}: {
    params: { postId: string };
}) {
    const queryClient = useQueryClient();
    const [commentBody, setCommentBody] = useState("");
    const [reportReason, setReportReason] = useState("");
    const [actionError, setActionError] = useState<string | null>(null);

    const requireAuthOrRedirect = (): boolean => {
        if (typeof window === "undefined") return false;
        const token = localStorage.getItem("auth_token");
        if (token) return true;
        const next = window.location.pathname + window.location.search;
        window.location.href = `/login?next=${encodeURIComponent(next)}`;
        return false;
    };

    const extractError = (e: any): string => {
        return e?.response?.data?.detail || e?.message || "Request failed";
    };

    const {
        data: post,
        isLoading: postLoading,
        error: postError,
    } = useQuery({
        queryKey: ["post", params.postId],
        queryFn: () => postsApi.getPost(params.postId),
    });

    const { data: comments, isLoading: commentsLoading } = useQuery({
        queryKey: ["comments", params.postId],
        queryFn: () => postsApi.getComments(params.postId),
    });

    const addComment = useMutation({
        mutationFn: async () => postsApi.addComment(params.postId, commentBody),
        onSuccess: async () => {
            setCommentBody("");
            await queryClient.invalidateQueries({
                queryKey: ["comments", params.postId],
            });
            await queryClient.invalidateQueries({
                queryKey: ["post", params.postId],
            });
        },
        onError: (e: any) => setActionError(extractError(e)),
    });

    const upvote = useMutation({
        mutationFn: async () => engagementApi.upvote(params.postId),
        onSuccess: async () => {
            await queryClient.invalidateQueries({
                queryKey: ["post", params.postId],
            });
            await queryClient.invalidateQueries({ queryKey: ["feed"] });
        },
        onError: (e: any) => setActionError(extractError(e)),
    });

    const downvote = useMutation({
        mutationFn: async () => engagementApi.downvote(params.postId),
        onSuccess: async () => {
            await queryClient.invalidateQueries({
                queryKey: ["post", params.postId],
            });
            await queryClient.invalidateQueries({ queryKey: ["feed"] });
        },
        onError: (e: any) => setActionError(extractError(e)),
    });

    const report = useMutation({
        mutationFn: async () =>
            engagementApi.report(
                params.postId,
                reportReason || "Inappropriate"
            ),
        onSuccess: () => setReportReason(""),
        onError: (e: any) => setActionError(extractError(e)),
    });

    const handleUpvote = () => {
        setActionError(null);
        if (!requireAuthOrRedirect()) return;
        upvote.mutate();
    };

    const handleDownvote = () => {
        setActionError(null);
        if (!requireAuthOrRedirect()) return;
        downvote.mutate();
    };

    const handleReport = () => {
        setActionError(null);
        if (!requireAuthOrRedirect()) return;
        report.mutate();
    };

    const handleAddComment = () => {
        setActionError(null);
        if (!requireAuthOrRedirect()) return;
        addComment.mutate();
    };

    if (postLoading) {
        return (
            <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
                <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
                    <p className="text-gray-600 dark:text-gray-400">
                        Loading post...
                    </p>
                </div>
            </div>
        );
    }

    if (postError || !post) {
        return (
            <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
                <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
                    <p className="text-red-700 dark:text-red-300">
                        Failed to load post.
                    </p>
                    <Link
                        href="/"
                        className="inline-flex items-center mt-4 text-primary-500 hover:text-primary-600"
                    >
                        <ArrowLeft className="w-4 h-4 mr-2" /> Back to feed
                    </Link>
                </div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
            <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
                <Link
                    href="/"
                    className="inline-flex items-center text-primary-500 hover:text-primary-600 mb-6"
                >
                    <ArrowLeft className="w-4 h-4 mr-2" /> Back
                </Link>

                <article className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
                    <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
                        {post.title}
                    </h1>
                    <p className="text-gray-600 dark:text-gray-300 whitespace-pre-wrap">
                        {post.body}
                    </p>

                    {actionError ? (
                        <div className="mt-4 text-sm text-red-700 dark:text-red-300">
                            {actionError}
                        </div>
                    ) : null}

                    <div className="mt-6 flex flex-wrap items-center gap-3">
                        <button
                            onClick={handleUpvote}
                            className="inline-flex items-center px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700 text-gray-700 dark:text-gray-200 hover:bg-gray-50 dark:hover:bg-gray-700"
                        >
                            <ThumbsUp className="w-4 h-4 mr-2" /> Upvote
                        </button>
                        <button
                            onClick={handleDownvote}
                            className="inline-flex items-center px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700 text-gray-700 dark:text-gray-200 hover:bg-gray-50 dark:hover:bg-gray-700"
                        >
                            <ThumbsDown className="w-4 h-4 mr-2" /> Downvote
                        </button>
                    </div>

                    <div className="mt-6 flex items-center gap-2">
                        <Flag className="w-4 h-4 text-gray-500" />
                        <input
                            value={reportReason}
                            onChange={(e) => setReportReason(e.target.value)}
                            placeholder="Report reason"
                            className="flex-1 px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 text-gray-900 dark:text-white"
                        />
                        <button
                            onClick={handleReport}
                            className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700"
                        >
                            Report
                        </button>
                    </div>
                </article>

                <section id="comments" className="mt-8">
                    <div className="flex items-center gap-2 mb-4">
                        <MessageCircle className="w-5 h-5 text-primary-500" />
                        <h2 className="text-xl font-bold text-gray-900 dark:text-white">
                            Comments
                        </h2>
                    </div>

                    <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
                        <div className="flex gap-2">
                            <textarea
                                value={commentBody}
                                onChange={(e) => setCommentBody(e.target.value)}
                                placeholder="Write a comment..."
                                className="flex-1 min-h-[90px] px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 text-gray-900 dark:text-white"
                            />
                            <button
                                onClick={handleAddComment}
                                disabled={
                                    !commentBody.trim() || addComment.isPending
                                }
                                className="px-4 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 disabled:opacity-50"
                            >
                                Post
                            </button>
                        </div>

                        <div className="mt-6 space-y-4">
                            {commentsLoading ? (
                                <p className="text-gray-600 dark:text-gray-400">
                                    Loading comments...
                                </p>
                            ) : comments && comments.length > 0 ? (
                                comments.map((c) => (
                                    <div
                                        key={c.comment_id}
                                        className="border-t border-gray-200 dark:border-gray-700 pt-4"
                                    >
                                        <p className="text-sm text-gray-500 dark:text-gray-400 mb-1">
                                            {c.author?.username || "Anonymous"}
                                        </p>
                                        <p className="text-gray-800 dark:text-gray-200 whitespace-pre-wrap">
                                            {c.body}
                                        </p>
                                    </div>
                                ))
                            ) : (
                                <p className="text-gray-600 dark:text-gray-400">
                                    No comments yet.
                                </p>
                            )}
                        </div>
                    </div>
                </section>
            </div>
        </div>
    );
}
