"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { postsApi, engagementApi } from "@/lib/api";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { updatePostMetricsEverywhere } from "@/lib/query-cache";
import { ReadMode } from "@/components/reader/ReadMode";
import type { Comment } from "@/types";
import { trackEvent } from "@/lib/analytics";
import {
    ArrowLeft,
    MessageCircle,
    ThumbsUp,
    ThumbsDown,
    Flag,
    ChevronDown,
    ChevronRight,
    Bookmark,
} from "lucide-react";

export default function PostDetailPage({
    params,
}: {
    params: { postId: string };
}) {
    const queryClient = useQueryClient();
    const dwellStartRef = useRef<number | null>(null);
    const maxScrollDepthPctRef = useRef<number>(0);
    const [commentBody, setCommentBody] = useState("");
    const [replyTo, setReplyTo] = useState<string | null>(null);
    const [commentSort, setCommentSort] = useState<"best" | "new">("best");
    const [collapsed, setCollapsed] = useState<Record<string, boolean>>({});
    const [reportReason, setReportReason] = useState("");
    const [actionError, setActionError] = useState<string | null>(null);
    const [revealSensitive, setRevealSensitive] = useState(false);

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

    useEffect(() => {
        if (typeof window === "undefined") return;
        dwellStartRef.current = Date.now();
        maxScrollDepthPctRef.current = 0;

        trackEvent({
            event_name: "page_view",
            surface: "post_detail",
            post_id: params.postId,
        });

        const onScroll = () => {
            try {
                const doc = document.documentElement;
                const scrollTop = window.scrollY || doc.scrollTop || 0;
                const maxScrollable = Math.max(
                    0,
                    (doc.scrollHeight || 0) - window.innerHeight
                );
                const pct =
                    maxScrollable > 0
                        ? Math.min(
                              100,
                              Math.round((scrollTop / maxScrollable) * 100)
                          )
                        : 0;
                if (pct > maxScrollDepthPctRef.current)
                    maxScrollDepthPctRef.current = pct;
            } catch {
                // ignore
            }
        };

        window.addEventListener("scroll", onScroll, { passive: true });
        onScroll();

        return () => {
            window.removeEventListener("scroll", onScroll);
            const start = dwellStartRef.current;
            const durationMs = start ? Math.max(0, Date.now() - start) : null;
            trackEvent({
                event_name: "post_dwell",
                surface: "post_detail",
                post_id: params.postId,
                properties: {
                    duration_ms: durationMs,
                    max_scroll_depth_pct: maxScrollDepthPctRef.current,
                },
            });
        };
    }, [params.postId]);

    const { data: comments, isLoading: commentsLoading } = useQuery({
        queryKey: ["comments", params.postId, commentSort],
        queryFn: () =>
            postsApi.getComments(params.postId, { sort: commentSort }),
    });

    const addComment = useMutation({
        mutationFn: async () =>
            postsApi.addComment(params.postId, commentBody, replyTo),
        onSuccess: async (created) => {
            setCommentBody("");
            setReplyTo(null);

            // Make the new comment appear immediately.
            queryClient.setQueryData(
                ["comments", params.postId, commentSort],
                (old: any) => {
                    const list = Array.isArray(old) ? old : [];
                    if (
                        created?.comment_id &&
                        list.some(
                            (c: any) => c?.comment_id === created.comment_id
                        )
                    ) {
                        return list;
                    }
                    return [...list, created];
                }
            );

            // Update comment counts everywhere without needing a page refresh.
            updatePostMetricsEverywhere(queryClient, params.postId, (m) => ({
                ...m,
                comments: m.comments + 1,
            }));

            await queryClient.invalidateQueries({
                queryKey: ["comments", params.postId],
            });
            await queryClient.invalidateQueries({
                queryKey: ["post", params.postId],
            });
            await queryClient.invalidateQueries({ queryKey: ["feed"] });
            await queryClient.invalidateQueries({ queryKey: ["explore"] });
            await queryClient.invalidateQueries({ queryKey: ["topic"] });
            await queryClient.invalidateQueries({ queryKey: ["my-posts"] });

            trackEvent({
                event_name: replyTo
                    ? "comment_reply_created"
                    : "comment_created",
                surface: "post_detail",
                post_id: params.postId,
                comment_id: created?.comment_id,
                properties: { parent_comment_id: replyTo || null },
            });
        },
        onError: (e: any) => setActionError(extractError(e)),
    });

    const upvote = useMutation({
        mutationFn: async () => engagementApi.upvote(params.postId),
        onMutate: async () => {
            updatePostMetricsEverywhere(queryClient, params.postId, (m) => ({
                ...m,
                upvotes: m.upvotes + 1,
            }));
        },
        onSettled: async () => {
            await queryClient.invalidateQueries({
                queryKey: ["post", params.postId],
            });
            await queryClient.invalidateQueries({ queryKey: ["feed"] });
            await queryClient.invalidateQueries({ queryKey: ["explore"] });
            await queryClient.invalidateQueries({ queryKey: ["topic"] });
            await queryClient.invalidateQueries({ queryKey: ["my-posts"] });
        },
        onError: (e: any) => setActionError(extractError(e)),
    });

    const downvote = useMutation({
        mutationFn: async () => engagementApi.downvote(params.postId),
        onMutate: async () => {
            // We don't expose a downvote count, but we still want the UI to stay “fresh”.
            updatePostMetricsEverywhere(queryClient, params.postId, (m) => m);
        },
        onSettled: async () => {
            await queryClient.invalidateQueries({
                queryKey: ["post", params.postId],
            });
            await queryClient.invalidateQueries({ queryKey: ["feed"] });
            await queryClient.invalidateQueries({ queryKey: ["explore"] });
            await queryClient.invalidateQueries({ queryKey: ["topic"] });
            await queryClient.invalidateQueries({ queryKey: ["my-posts"] });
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

    const saveMutation = useMutation({
        mutationFn: async (nextSaved: boolean) => {
            if (nextSaved) {
                await postsApi.savePost(params.postId);
            } else {
                await postsApi.unsavePost(params.postId);
            }
            return nextSaved;
        },
        onMutate: async (nextSaved) => {
            const update = (old: any) => {
                if (!old) return old;
                if (Array.isArray(old)) {
                    return old.map((p) =>
                        p?.post_id === params.postId
                            ? { ...p, is_saved: nextSaved }
                            : p
                    );
                }
                if (typeof old === "object" && Array.isArray(old.items)) {
                    return {
                        ...old,
                        items: old.items.map((p: any) =>
                            p?.post_id === params.postId
                                ? { ...p, is_saved: nextSaved }
                                : p
                        ),
                    };
                }
                if (old?.post_id === params.postId) {
                    return { ...old, is_saved: nextSaved };
                }
                return old;
            };

            queryClient.setQueryData(["post", params.postId], (old: any) =>
                update(old)
            );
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
        },
        onError: (e: any) => setActionError(extractError(e)),
        onSettled: async () => {
            await queryClient.invalidateQueries({
                queryKey: ["post", params.postId],
            });
            await queryClient.invalidateQueries({ queryKey: ["saved"] });
        },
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

    const handleSave = () => {
        setActionError(null);
        if (!requireAuthOrRedirect()) return;
        saveMutation.mutate(!post?.is_saved);
    };

    const handleAddComment = () => {
        setActionError(null);
        if (!requireAuthOrRedirect()) return;
        addComment.mutate();
    };

    const voteOnComment = useMutation({
        mutationFn: async ({
            commentId,
            dir,
        }: {
            commentId: string;
            dir: 1 | -1;
        }) => {
            if (dir === 1) {
                await engagementApi.upvoteComment(params.postId, commentId);
            } else {
                await engagementApi.downvoteComment(params.postId, commentId);
            }
            return { commentId, dir };
        },
        onMutate: async ({ commentId, dir }) => {
            queryClient.setQueryData(
                ["comments", params.postId, commentSort],
                (old: Comment[] | undefined) => {
                    if (!Array.isArray(old)) return old;
                    return old.map((c) => {
                        if (c.comment_id !== commentId) return c;
                        const current =
                            typeof c.upvotes === "number" ? c.upvotes : 0;
                        return { ...c, upvotes: current + (dir === 1 ? 1 : 0) };
                    });
                }
            );
        },
        onError: (e: any) => setActionError(extractError(e)),
        onSettled: async () => {
            await queryClient.invalidateQueries({
                queryKey: ["comments", params.postId],
            });
        },
    });

    const toggleCollapsed = (commentId: string) => {
        setCollapsed((c) => {
            const next = !c[commentId];
            trackEvent({
                event_name: "comment_collapse_toggled",
                surface: "post_detail",
                post_id: params.postId,
                comment_id: commentId,
                properties: { collapsed: next },
            });
            return { ...c, [commentId]: next };
        });
    };

    const buildThread = (list: Comment[] | undefined) => {
        const byId = new Map<string, Comment>();
        const children = new Map<string, Comment[]>();
        const roots: Comment[] = [];
        for (const c of list || []) {
            byId.set(c.comment_id, c);
        }
        for (const c of list || []) {
            const parent = c.parent_comment_id;
            if (parent && byId.has(parent)) {
                const arr = children.get(parent) || [];
                arr.push(c);
                children.set(parent, arr);
            } else {
                roots.push(c);
            }
        }
        return { roots, children };
    };

    const renderComment = (
        c: Comment,
        depth: number,
        childrenMap: Map<string, Comment[]>
    ) => {
        const replies = childrenMap.get(c.comment_id) || [];
        const isCollapsed = !!collapsed[c.comment_id];

        return (
            <div key={c.comment_id} className="mt-3">
                <div
                    className="rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 p-3"
                    style={{ marginLeft: depth * 14 }}
                >
                    <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                            <div className="text-sm text-gray-600 dark:text-gray-400">
                                <span className="font-medium text-gray-800 dark:text-gray-200">
                                    {c.author?.username || "Anonymous"}
                                </span>
                                <span className="mx-2">•</span>
                                <span>
                                    {new Date(c.created_at).toLocaleString()}
                                </span>
                            </div>
                            <div className="mt-2 text-gray-900 dark:text-white whitespace-pre-wrap break-words">
                                {c.body}
                            </div>
                        </div>

                        {replies.length > 0 ? (
                            <button
                                type="button"
                                onClick={() => toggleCollapsed(c.comment_id)}
                                className="flex items-center gap-1 text-sm text-gray-600 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white"
                                title={isCollapsed ? "Expand" : "Collapse"}
                            >
                                {isCollapsed ? (
                                    <ChevronRight className="w-4 h-4" />
                                ) : (
                                    <ChevronDown className="w-4 h-4" />
                                )}
                                {replies.length}
                            </button>
                        ) : null}
                    </div>

                    <div className="mt-3 flex items-center gap-3 text-sm">
                        <button
                            type="button"
                            onClick={() => {
                                setActionError(null);
                                if (!requireAuthOrRedirect()) return;
                                voteOnComment.mutate({
                                    commentId: c.comment_id,
                                    dir: 1,
                                });
                            }}
                            className="rounded-lg border border-gray-200 dark:border-gray-700 px-2 py-1 text-gray-700 dark:text-gray-200 hover:bg-gray-50 dark:hover:bg-gray-700"
                            title="Upvote"
                        >
                            Upvote ({c.upvotes || 0})
                        </button>

                        <button
                            type="button"
                            onClick={() => {
                                if (!post?.is_locked) {
                                    setReplyTo(c.comment_id);
                                }
                            }}
                            disabled={!!post?.is_locked}
                            className={`rounded-lg border px-2 py-1 ${
                                post?.is_locked
                                    ? "border-gray-200 dark:border-gray-700 text-gray-400 cursor-not-allowed"
                                    : "border-gray-200 dark:border-gray-700 text-gray-700 dark:text-gray-200 hover:bg-gray-50 dark:hover:bg-gray-700"
                            }`}
                            title={post?.is_locked ? "Thread locked" : "Reply"}
                        >
                            Reply
                        </button>
                    </div>
                </div>

                {!isCollapsed
                    ? replies.map((r) =>
                          renderComment(r, Math.min(depth + 1, 10), childrenMap)
                      )
                    : null}
            </div>
        );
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

                <div className="mb-6">
                    <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
                        {post.title}
                    </h1>
                    <div className="text-sm text-gray-600 dark:text-gray-400">
                        {post.topic_id} • {post.language}
                    </div>
                </div>

                <div className="relative">
                    <div
                        className={
                            post.should_blur && !revealSensitive
                                ? "blur-sm select-none"
                                : ""
                        }
                    >
                        <ReadMode title={post.title} body={post.body} />
                    </div>

                    {post.should_blur && !revealSensitive ? (
                        <div className="absolute inset-0 flex items-center justify-center">
                            <button
                                type="button"
                                onClick={() => setRevealSensitive(true)}
                                className="rounded-lg bg-black/60 px-4 py-2 text-sm font-medium text-white"
                            >
                                Sensitive content — click to view
                            </button>
                        </div>
                    ) : null}
                </div>

                <article className="mt-6 bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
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
                            <ThumbsUp className="w-4 h-4 mr-2" /> Upvote (
                            {post.metrics?.upvotes || 0})
                        </button>

                        <button
                            onClick={handleDownvote}
                            className="inline-flex items-center px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700 text-gray-700 dark:text-gray-200 hover:bg-gray-50 dark:hover:bg-gray-700"
                        >
                            <ThumbsDown className="w-4 h-4 mr-2" /> Downvote
                        </button>

                        <button
                            onClick={handleSave}
                            className={`inline-flex items-center px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-700 ${
                                post.is_saved
                                    ? "text-primary-600 dark:text-primary-400"
                                    : "text-gray-700 dark:text-gray-200"
                            }`}
                            title={post.is_saved ? "Unsave" : "Save"}
                        >
                            <Bookmark className="w-4 h-4 mr-2" />
                            {post.is_saved ? "Saved" : "Save"}
                        </button>
                    </div>

                    {post.is_locked ? (
                        <div className="mt-4 rounded-lg border border-yellow-200 dark:border-yellow-900 bg-yellow-50 dark:bg-yellow-900/20 p-3 text-sm text-yellow-800 dark:text-yellow-200">
                            This thread is locked. New comments are disabled.
                        </div>
                    ) : null}

                    <div className="mt-4 text-sm text-gray-600 dark:text-gray-300 flex flex-wrap gap-x-4 gap-y-1">
                        <span>Views: {post.metrics?.views || 0}</span>
                        <span>Comments: {post.metrics?.comments || 0}</span>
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
                            disabled={!reportReason.trim() || report.isPending}
                            className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 disabled:opacity-50"
                        >
                            Report
                        </button>
                    </div>

                    <div className="mt-10">
                        <div className="flex items-center justify-between mb-3">
                            <div className="flex items-center gap-2 text-gray-700 dark:text-gray-200">
                                <MessageCircle className="w-4 h-4" />
                                <span className="font-medium">Comments</span>
                            </div>

                            <div className="flex items-center gap-2">
                                <span className="text-sm text-gray-600 dark:text-gray-400">
                                    Sort
                                </span>
                                <select
                                    value={commentSort}
                                    onChange={(e) => {
                                        const next = e.target.value as any;
                                        const prev = commentSort;
                                        setCommentSort(next);
                                        trackEvent({
                                            event_name: "comment_sort_changed",
                                            surface: "post_detail",
                                            post_id: params.postId,
                                            properties: { prev, next },
                                        });
                                    }}
                                    className="rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 px-3 py-2 text-sm text-gray-900 dark:text-white"
                                >
                                    <option value="best">Best</option>
                                    <option value="new">New</option>
                                </select>
                            </div>
                        </div>

                        <div className="rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 p-3">
                            <div className="text-sm text-gray-600 dark:text-gray-400 mb-2">
                                {replyTo ? (
                                    <span>
                                        Replying to{" "}
                                        <span className="font-mono">
                                            {replyTo}
                                        </span>
                                        <button
                                            type="button"
                                            onClick={() => setReplyTo(null)}
                                            className="ml-2 text-primary-500 hover:text-primary-600"
                                        >
                                            cancel
                                        </button>
                                    </span>
                                ) : (
                                    <span>Write a comment</span>
                                )}
                            </div>

                            <textarea
                                value={commentBody}
                                onChange={(e) => setCommentBody(e.target.value)}
                                placeholder={
                                    post.is_locked
                                        ? "Thread locked"
                                        : "Write a comment…"
                                }
                                disabled={
                                    !!post.is_locked || addComment.isPending
                                }
                                className="w-full min-h-[96px] px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 text-gray-900 dark:text-white disabled:opacity-60"
                            />
                            <div className="mt-2 flex justify-end">
                                <button
                                    onClick={handleAddComment}
                                    disabled={
                                        !!post.is_locked ||
                                        addComment.isPending ||
                                        !commentBody.trim()
                                    }
                                    className="px-4 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 disabled:opacity-50"
                                >
                                    Post
                                </button>
                            </div>
                        </div>

                        <div className="mt-6">
                            {commentsLoading ? (
                                <p className="text-gray-600 dark:text-gray-400">
                                    Loading comments...
                                </p>
                            ) : !comments || comments.length === 0 ? (
                                <p className="text-gray-600 dark:text-gray-400">
                                    No comments yet.
                                </p>
                            ) : (
                                (() => {
                                    const thread = buildThread(
                                        comments as Comment[]
                                    );
                                    return (
                                        <div>
                                            {thread.roots.map((c) =>
                                                renderComment(
                                                    c,
                                                    0,
                                                    thread.children
                                                )
                                            )}
                                        </div>
                                    );
                                })()
                            )}
                        </div>
                    </div>
                </article>
            </div>
        </div>
    );
}
