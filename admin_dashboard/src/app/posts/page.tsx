"use client";

import { useMemo, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";
import { RichTextEditor } from "@/components/editor/RichTextEditor";
import { ReadMode } from "@/components/reader/ReadMode";

type AdminPost = {
    post_id: string;
    user_id: string;
    title: string;
    created_at: string;
    wilaya_id: number;
    topic_id: string;
    language: string;
    moderation_status: string;
};

export default function PostsPage() {
    const [q, setQ] = useState("");
    const [selected, setSelected] = useState<AdminPost | null>(null);
    const [locked, setLocked] = useState<boolean>(false);
    const [form, setForm] = useState({
        title: "",
        body: "",
        topic_id: "",
        language: "en",
        moderation_status: "active",
    });

    const postsQuery = useQuery({
        queryKey: ["admin", "posts", q],
        queryFn: async () => {
            const res = await adminApi.get<AdminPost[]>("/admin/posts", {
                params: { q: q.trim() || undefined, page: 1, page_size: 50 },
            });
            return res.data;
        },
        retry: false,
    });

    const loadPostDetails = async (post_id: string) => {
        const res = await adminApi.get(`/posts/${encodeURIComponent(post_id)}`);
        return res.data as any;
    };

    const updateMutation = useMutation({
        mutationFn: async () => {
            if (!selected) return;
            const body: any = {
                title: form.title || undefined,
                body: form.body || undefined,
                topic_id: form.topic_id || undefined,
                language: form.language || undefined,
                moderation_status: form.moderation_status || undefined,
            };
            const res = await adminApi.patch(
                `/admin/posts/${selected.post_id}`,
                body
            );
            return res.data as any;
        },
        onSuccess: async () => {
            postsQuery.refetch();
            if (selected) {
                const refreshed = (postsQuery.data || []).find(
                    (p) => p.post_id === selected.post_id
                );
                if (refreshed) setSelected(refreshed);
            }
        },
    });

    const quickAction = useMutation({
        mutationFn: async (status: string) => {
            if (!selected) return;
            const res = await adminApi.patch(
                `/admin/posts/${selected.post_id}`,
                {
                    moderation_status: status,
                }
            );
            return res.data;
        },
        onSuccess: () => {
            postsQuery.refetch();
        },
    });

    const lockMutation = useMutation({
        mutationFn: async (nextLocked: boolean) => {
            if (!selected) return;
            const res = await adminApi.post(
                `/admin/posts/${selected.post_id}/lock`,
                { locked: nextLocked }
            );
            return res.data as any;
        },
        onSuccess: (_res, nextLocked) => {
            setLocked(!!nextLocked);
        },
    });

    const tableRows = useMemo(() => postsQuery.data || [], [postsQuery.data]);

    return (
        <div className="p-8 space-y-6">
            <div>
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                    Posts
                </h1>
                <p className="text-gray-600 dark:text-gray-400 mt-2">
                    Review and moderate posts from the lakehouse feed.
                </p>
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-4">
                <div className="flex gap-3">
                    <input
                        value={q}
                        onChange={(e) => setQ(e.target.value)}
                        placeholder="Search by title or topic"
                        className="flex-1 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                    />
                    <button
                        onClick={() => postsQuery.refetch()}
                        className="rounded-lg bg-primary-500 px-4 py-2 text-white font-medium hover:bg-primary-600 transition"
                    >
                        Search
                    </button>
                </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-2 bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                    <div className="flex items-center justify-between">
                        <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                            Recent Posts
                        </h2>
                        <button
                            onClick={() => postsQuery.refetch()}
                            className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                        >
                            Refresh
                        </button>
                    </div>

                    {postsQuery.isLoading ? (
                        <p className="mt-4 text-gray-600 dark:text-gray-400">
                            Loading...
                        </p>
                    ) : postsQuery.isError ? (
                        <p className="mt-4 text-red-600">
                            Failed to load posts.
                        </p>
                    ) : (
                        <div className="mt-4 overflow-x-auto">
                            <table className="min-w-full text-sm">
                                <thead>
                                    <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                                        <th className="py-2 pr-4">Title</th>
                                        <th className="py-2 pr-4">Topic</th>
                                        <th className="py-2 pr-4">Lang</th>
                                        <th className="py-2 pr-4">Status</th>
                                        <th className="py-2 pr-4">Created</th>
                                    </tr>
                                </thead>
                                <tbody className="text-gray-800 dark:text-gray-200">
                                    {tableRows.map((p) => (
                                        <tr
                                            key={p.post_id}
                                            className={`border-b border-gray-200 dark:border-gray-700 cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-900/30 ${
                                                selected?.post_id === p.post_id
                                                    ? "bg-primary-50 dark:bg-primary-900/20"
                                                    : ""
                                            }`}
                                            onClick={async () => {
                                                setSelected(p);
                                                const details =
                                                    await loadPostDetails(
                                                        p.post_id
                                                    );
                                                setLocked(!!details?.is_locked);
                                                setForm({
                                                    title:
                                                        details.title ||
                                                        p.title,
                                                    body: details.body || "",
                                                    topic_id:
                                                        details.topic_id ||
                                                        p.topic_id,
                                                    language:
                                                        details.language ||
                                                        p.language,
                                                    moderation_status:
                                                        p.moderation_status ||
                                                        "active",
                                                });
                                            }}
                                        >
                                            <td className="py-2 pr-4 font-medium max-w-[420px] truncate">
                                                {p.title}
                                            </td>
                                            <td className="py-2 pr-4">
                                                {p.topic_id}
                                            </td>
                                            <td className="py-2 pr-4">
                                                {p.language}
                                            </td>
                                            <td className="py-2 pr-4">
                                                <span className="rounded-full px-2 py-1 text-xs border border-gray-300 dark:border-gray-600">
                                                    {p.moderation_status ||
                                                        "active"}
                                                </span>
                                            </td>
                                            <td className="py-2 pr-4 whitespace-nowrap">
                                                {p.created_at
                                                    ? new Date(
                                                          p.created_at
                                                      ).toLocaleString()
                                                    : "—"}
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    )}
                </div>

                <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                    <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                        Edit / Moderate
                    </h2>
                    {!selected ? (
                        <p className="mt-3 text-gray-600 dark:text-gray-400">
                            Select a post to edit or moderate.
                        </p>
                    ) : (
                        <div className="mt-4 space-y-3">
                            <div className="rounded-lg border border-gray-200 dark:border-gray-700 p-3">
                                <div className="flex items-center justify-between">
                                    <div>
                                        <div className="text-sm font-medium text-gray-900 dark:text-white">
                                            Thread Lock
                                        </div>
                                        <div className="text-xs text-gray-600 dark:text-gray-400">
                                            {locked
                                                ? "Locked (no new comments)"
                                                : "Open"}
                                        </div>
                                    </div>
                                    <button
                                        onClick={() =>
                                            lockMutation.mutate(!locked)
                                        }
                                        className={`rounded-lg px-3 py-2 text-xs font-medium transition ${
                                            locked
                                                ? "bg-primary-500 text-white hover:bg-primary-600"
                                                : "border border-gray-300 dark:border-gray-600 hover:bg-gray-50 dark:hover:bg-gray-900/30"
                                        }`}
                                    >
                                        {locked ? "Unlock" : "Lock"}
                                    </button>
                                </div>
                            </div>

                            <div className="flex gap-2">
                                <button
                                    onClick={() => quickAction.mutate("active")}
                                    className="flex-1 rounded-lg border border-gray-300 dark:border-gray-600 px-3 py-2 text-sm hover:bg-gray-50 dark:hover:bg-gray-900/30"
                                >
                                    Unhide
                                </button>
                                <button
                                    onClick={() => quickAction.mutate("hidden")}
                                    className="flex-1 rounded-lg border border-gray-300 dark:border-gray-600 px-3 py-2 text-sm hover:bg-gray-50 dark:hover:bg-gray-900/30"
                                >
                                    Hide
                                </button>
                                <button
                                    onClick={() =>
                                        quickAction.mutate("deleted")
                                    }
                                    className="flex-1 rounded-lg border border-red-300 dark:border-red-700 px-3 py-2 text-sm text-red-700 dark:text-red-300 hover:bg-red-50 dark:hover:bg-red-900/20"
                                >
                                    Delete
                                </button>
                            </div>

                            <div>
                                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                    Title
                                </label>
                                <input
                                    value={form.title}
                                    onChange={(e) =>
                                        setForm((f) => ({
                                            ...f,
                                            title: e.target.value,
                                        }))
                                    }
                                    className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                    Body
                                </label>
                                <div className="mt-1">
                                    <RichTextEditor
                                        value={form.body}
                                        onChange={(html) =>
                                            setForm((f) => ({
                                                ...f,
                                                body: html,
                                            }))
                                        }
                                    />
                                </div>
                            </div>
                            <div className="grid grid-cols-2 gap-3">
                                <div>
                                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                        Topic
                                    </label>
                                    <input
                                        value={form.topic_id}
                                        onChange={(e) =>
                                            setForm((f) => ({
                                                ...f,
                                                topic_id: e.target.value,
                                            }))
                                        }
                                        className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                                    />
                                </div>
                                <div>
                                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                        Language
                                    </label>
                                    <input
                                        value={form.language}
                                        onChange={(e) =>
                                            setForm((f) => ({
                                                ...f,
                                                language: e.target.value,
                                            }))
                                        }
                                        className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                                    />
                                </div>
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                    Moderation Status
                                </label>
                                <select
                                    value={form.moderation_status}
                                    onChange={(e) =>
                                        setForm((f) => ({
                                            ...f,
                                            moderation_status: e.target.value,
                                        }))
                                    }
                                    className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                                >
                                    <option value="active">active</option>
                                    <option value="hidden">hidden</option>
                                    <option value="deleted">deleted</option>
                                </select>
                            </div>

                            <button
                                onClick={() => updateMutation.mutate()}
                                disabled={updateMutation.isPending}
                                className="w-full rounded-lg bg-primary-500 px-4 py-2 text-white font-medium hover:bg-primary-600 transition disabled:opacity-60"
                            >
                                {updateMutation.isPending
                                    ? "Saving..."
                                    : "Save Changes"}
                            </button>

                            <div className="pt-2">
                                <div className="text-sm font-semibold text-gray-900 dark:text-white mb-2">
                                    Preview (Read mode)
                                </div>
                                <ReadMode body={form.body} />
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
