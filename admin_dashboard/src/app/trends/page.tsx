"use client";

import { useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";

type TrendItem = {
    topic_id: string;
    topic_name: string;
    trend_score: number;
    trend_type: string;
    post_count: number;
    wilaya_id?: number | null;
};

export default function TrendsPage() {
    const trendsQuery = useQuery({
        queryKey: ["trends"],
        queryFn: async () => {
            const res = await adminApi.get<TrendItem[]>("/trends", {
                params: { limit: 50 },
            });
            return res.data;
        },
        retry: false,
        refetchInterval: 60000,
    });

    return (
        <div className="p-8 space-y-6">
            <div>
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                    Trends Analytics
                </h1>
                <p className="text-gray-600 dark:text-gray-400 mt-2">
                    Real trends computed from curated/staged tables when
                    available, with safe fallbacks.
                </p>
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <div className="flex items-center justify-between">
                    <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                        Top Topics
                    </h2>
                    <button
                        onClick={() => trendsQuery.refetch()}
                        className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Refresh
                    </button>
                </div>

                {trendsQuery.isLoading ? (
                    <p className="mt-4 text-gray-600 dark:text-gray-400">
                        Loading...
                    </p>
                ) : trendsQuery.isError ? (
                    <p className="mt-4 text-red-600">Failed to load trends.</p>
                ) : (
                    <div className="mt-4 overflow-x-auto">
                        <table className="min-w-full text-sm">
                            <thead>
                                <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                                    <th className="py-2 pr-4">Topic</th>
                                    <th className="py-2 pr-4">Posts</th>
                                    <th className="py-2 pr-4">Score</th>
                                    <th className="py-2 pr-4">Type</th>
                                    <th className="py-2 pr-4">Wilaya</th>
                                </tr>
                            </thead>
                            <tbody className="text-gray-800 dark:text-gray-200">
                                {(trendsQuery.data || []).map((t) => (
                                    <tr
                                        key={`${t.topic_id}-${
                                            t.wilaya_id ?? "all"
                                        }`}
                                        className="border-b border-gray-200 dark:border-gray-700"
                                    >
                                        <td className="py-2 pr-4 font-medium">
                                            {t.topic_name || t.topic_id}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {t.post_count.toLocaleString()}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {Number(t.trend_score || 0).toFixed(
                                                2
                                            )}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {t.trend_type}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {t.wilaya_id ?? "—"}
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
