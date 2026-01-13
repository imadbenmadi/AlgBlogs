"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";

type ReportItem = {
    post_id: string;
    reports: number;
    last_reason?: string | null;
    last_reported_at?: string | null;
    post_title?: string | null;
    moderation_status: string;
};

export default function ModerationPage() {
    const reportsQuery = useQuery({
        queryKey: ["admin", "moderation", "reports"],
        queryFn: async () => {
            const res = await adminApi.get<ReportItem[]>(
                "/admin/moderation/reports",
                { params: { limit: 100 } }
            );
            return res.data;
        },
        retry: false,
        refetchInterval: 30000,
    });

    const resolveMutation = useMutation({
        mutationFn: async (postId: string) => {
            const res = await adminApi.post(
                `/admin/moderation/reports/${encodeURIComponent(
                    postId
                )}/resolve`
            );
            return res.data;
        },
        onSuccess: () => reportsQuery.refetch(),
    });

    const setPostStatus = useMutation({
        mutationFn: async ({
            postId,
            status,
        }: {
            postId: string;
            status: string;
        }) => {
            const res = await adminApi.patch(
                `/admin/posts/${encodeURIComponent(postId)}`,
                {
                    moderation_status: status,
                }
            );
            return res.data;
        },
        onSuccess: () => reportsQuery.refetch(),
    });

    return (
        <div className="p-8 space-y-6">
            <div>
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                    Moderation
                </h1>
                <p className="text-gray-600 dark:text-gray-400 mt-2">
                    Real moderation queue based on report events.
                </p>
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <div className="flex items-center justify-between">
                    <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                        Reported Posts
                    </h2>
                    <button
                        onClick={() => reportsQuery.refetch()}
                        className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Refresh
                    </button>
                </div>

                {reportsQuery.isLoading ? (
                    <p className="mt-4 text-gray-600 dark:text-gray-400">
                        Loading...
                    </p>
                ) : reportsQuery.isError ? (
                    <p className="mt-4 text-red-600">Failed to load reports.</p>
                ) : (reportsQuery.data || []).length === 0 ? (
                    <p className="mt-4 text-gray-600 dark:text-gray-400">
                        No open reports.
                    </p>
                ) : (
                    <div className="mt-4 overflow-x-auto">
                        <table className="min-w-full text-sm">
                            <thead>
                                <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                                    <th className="py-2 pr-4">Post</th>
                                    <th className="py-2 pr-4">Reports</th>
                                    <th className="py-2 pr-4">Last reason</th>
                                    <th className="py-2 pr-4">Status</th>
                                    <th className="py-2 pr-4">Actions</th>
                                </tr>
                            </thead>
                            <tbody className="text-gray-800 dark:text-gray-200">
                                {(reportsQuery.data || []).map((r) => (
                                    <tr
                                        key={r.post_id}
                                        className="border-b border-gray-200 dark:border-gray-700"
                                    >
                                        <td className="py-2 pr-4">
                                            <div className="font-medium max-w-[420px] truncate">
                                                {r.post_title || r.post_id}
                                            </div>
                                            <div className="text-xs text-gray-500 dark:text-gray-400">
                                                {r.post_id}
                                            </div>
                                        </td>
                                        <td className="py-2 pr-4">
                                            {r.reports.toLocaleString()}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {r.last_reason || "—"}
                                        </td>
                                        <td className="py-2 pr-4">
                                            <span className="rounded-full px-2 py-1 text-xs border border-gray-300 dark:border-gray-600">
                                                {r.moderation_status ||
                                                    "active"}
                                            </span>
                                        </td>
                                        <td className="py-2 pr-4">
                                            <div className="flex gap-2">
                                                <button
                                                    onClick={() =>
                                                        setPostStatus.mutate({
                                                            postId: r.post_id,
                                                            status: "hidden",
                                                        })
                                                    }
                                                    className="rounded-lg border border-gray-300 dark:border-gray-600 px-3 py-1 text-xs hover:bg-gray-50 dark:hover:bg-gray-900/30"
                                                >
                                                    Hide
                                                </button>
                                                <button
                                                    onClick={() =>
                                                        setPostStatus.mutate({
                                                            postId: r.post_id,
                                                            status: "deleted",
                                                        })
                                                    }
                                                    className="rounded-lg border border-red-300 dark:border-red-700 px-3 py-1 text-xs text-red-700 dark:text-red-300 hover:bg-red-50 dark:hover:bg-red-900/20"
                                                >
                                                    Delete
                                                </button>
                                                <button
                                                    onClick={() =>
                                                        resolveMutation.mutate(
                                                            r.post_id
                                                        )
                                                    }
                                                    className="rounded-lg bg-primary-500 px-3 py-1 text-xs text-white hover:bg-primary-600"
                                                >
                                                    Resolve
                                                </button>
                                            </div>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>
        </div>
    );
}
