"use client";

import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";

type CommunityHealthRow = {
    date: string;
    wilaya_id?: number | null;
    posts_count: number;
    comments_count: number;
    active_users: number;
    toxicity_rate?: number | null;
    report_rate?: number | null;
    flagged_rate?: number | null;
};

export default function CommunityHealthPage() {
    const [wilayaId, setWilayaId] = useState<string>("");
    const params = useMemo(() => {
        const w = wilayaId.trim();
        return {
            limit: 300,
            wilaya_id: w ? Number(w) : undefined,
        };
    }, [wilayaId]);

    const q = useQuery({
        queryKey: ["admin", "analytics", "community-health", params],
        queryFn: async () => {
            const res = await adminApi.get<CommunityHealthRow[]>(
                "/admin/analytics/community-health",
                { params }
            );
            return res.data;
        },
        retry: false,
        refetchInterval: 60000,
    });

    return (
        <div className="p-8 space-y-6">
            <div>
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                    Community Health
                </h1>
                <p className="text-gray-600 dark:text-gray-400 mt-2">
                    KPI rollups (posts, comments, active users, safety ratios).
                </p>
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <div className="flex flex-col sm:flex-row sm:items-end gap-4 justify-between">
                    <div>
                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                            Filter by Wilaya (optional)
                        </label>
                        <input
                            value={wilayaId}
                            onChange={(e) => setWilayaId(e.target.value)}
                            placeholder="e.g. 16"
                            inputMode="numeric"
                            className="mt-1 w-56 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-gray-900 dark:text-white"
                        />
                    </div>

                    <button
                        onClick={() => q.refetch()}
                        className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Refresh
                    </button>
                </div>

                {q.isLoading ? (
                    <p className="mt-4 text-gray-600 dark:text-gray-400">
                        Loading...
                    </p>
                ) : q.isError ? (
                    <p className="mt-4 text-red-600">
                        Failed to load community health.
                    </p>
                ) : (
                    <div className="mt-4 overflow-x-auto">
                        <table className="min-w-full text-sm">
                            <thead>
                                <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                                    <th className="py-2 pr-4">Date</th>
                                    <th className="py-2 pr-4">Wilaya</th>
                                    <th className="py-2 pr-4">Posts</th>
                                    <th className="py-2 pr-4">Comments</th>
                                    <th className="py-2 pr-4">Active Users</th>
                                    <th className="py-2 pr-4">Toxicity</th>
                                    <th className="py-2 pr-4">Reports</th>
                                    <th className="py-2 pr-4">Flagged</th>
                                </tr>
                            </thead>
                            <tbody className="text-gray-800 dark:text-gray-200">
                                {(q.data || []).map((r, idx) => (
                                    <tr
                                        key={`${r.date}-${
                                            r.wilaya_id ?? "all"
                                        }-${idx}`}
                                        className="border-b border-gray-200 dark:border-gray-700"
                                    >
                                        <td className="py-2 pr-4 font-medium">
                                            {r.date}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {r.wilaya_id ?? "—"}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {r.posts_count ?? 0}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {r.comments_count ?? 0}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {r.active_users ?? 0}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {Number(
                                                r.toxicity_rate || 0
                                            ).toFixed(3)}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {Number(r.report_rate || 0).toFixed(
                                                3
                                            )}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {Number(
                                                r.flagged_rate || 0
                                            ).toFixed(3)}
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
