"use client";

import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";

type EmotionRow = {
    date: string;
    topic_id: string;
    wilaya_id?: number | null;
    wilaya_name?: string | null;
    anger: number;
    joy: number;
    fear: number;
    sadness: number;
    neutral: number;
    emotion_volatility?: number | null;
    narrative_shift_flag?: boolean | null;
    sample_size?: number | null;
};

export default function EmotionAnalyticsPage() {
    const [wilayaId, setWilayaId] = useState<string>("");
    const params = useMemo(() => {
        const w = wilayaId.trim();
        return {
            limit: 300,
            wilaya_id: w ? Number(w) : undefined,
        };
    }, [wilayaId]);

    const q = useQuery({
        queryKey: ["admin", "analytics", "emotion", params],
        queryFn: async () => {
            const res = await adminApi.get<EmotionRow[]>(
                "/admin/analytics/emotion",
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
                    Emotion Analytics
                </h1>
                <p className="text-gray-600 dark:text-gray-400 mt-2">
                    Daily topic emotion distribution from curated enrichment.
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
                        Failed to load emotion analytics.
                    </p>
                ) : (
                    <div className="mt-4 overflow-x-auto">
                        <table className="min-w-full text-sm">
                            <thead>
                                <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                                    <th className="py-2 pr-4">Topic</th>
                                    <th className="py-2 pr-4">Wilaya</th>
                                    <th className="py-2 pr-4">Joy</th>
                                    <th className="py-2 pr-4">Neutral</th>
                                    <th className="py-2 pr-4">Anger</th>
                                    <th className="py-2 pr-4">Fear</th>
                                    <th className="py-2 pr-4">Sadness</th>
                                    <th className="py-2 pr-4">Volatility</th>
                                    <th className="py-2 pr-4">Shift</th>
                                    <th className="py-2 pr-4">N</th>
                                </tr>
                            </thead>
                            <tbody className="text-gray-800 dark:text-gray-200">
                                {(q.data || []).map((r, idx) => (
                                    <tr
                                        key={`${r.topic_id}-${
                                            r.wilaya_id ?? "all"
                                        }-${idx}`}
                                        className="border-b border-gray-200 dark:border-gray-700"
                                    >
                                        <td className="py-2 pr-4 font-medium">
                                            {r.topic_id}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {r.wilaya_id ?? "—"}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {Number(r.joy || 0).toFixed(2)}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {Number(r.neutral || 0).toFixed(2)}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {Number(r.anger || 0).toFixed(2)}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {Number(r.fear || 0).toFixed(2)}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {Number(r.sadness || 0).toFixed(2)}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {Number(
                                                r.emotion_volatility || 0
                                            ).toFixed(3)}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {r.narrative_shift_flag
                                                ? "Yes"
                                                : "No"}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {r.sample_size ?? "—"}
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
