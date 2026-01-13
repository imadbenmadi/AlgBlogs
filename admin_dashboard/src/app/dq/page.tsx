"use client";

import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";

type DQRunItem = {
    key: string;
    run_time?: string | null;
    dataset?: string | null;
    passed?: boolean | null;
    report_uri?: string | null;
};

function guessDataset(key: string): string | null {
    const m = key.match(
        /(?:^|\/)([a-zA-Z0-9_-]+?)(?:\/|_)(?:\d{4}-\d{2}-\d{2}|\d{8})/
    );
    if (m?.[1]) return m[1];
    return null;
}

export default function DataQualityPage() {
    const dqQuery = useQuery({
        queryKey: ["admin", "dq", "runs"],
        queryFn: async () => {
            const res = await adminApi.get<DQRunItem[]>("/admin/dq/runs", {
                params: { limit: 200 },
            });
            return res.data;
        },
        retry: false,
    });

    const rows = useMemo(() => dqQuery.data || [], [dqQuery.data]);

    return (
        <div className="p-8 space-y-6">
            <div>
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                    Data Quality
                </h1>
                <p className="text-gray-600 dark:text-gray-400 mt-2">
                    Latest DQ report artifacts (S3 or local fallback).
                </p>
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <div className="flex items-center justify-between">
                    <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                        Recent Runs
                    </h2>
                    <button
                        onClick={() => dqQuery.refetch()}
                        className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Refresh
                    </button>
                </div>

                {dqQuery.isLoading ? (
                    <p className="mt-4 text-gray-600 dark:text-gray-400">
                        Loading...
                    </p>
                ) : dqQuery.isError ? (
                    <p className="mt-4 text-red-600">Failed to load DQ runs.</p>
                ) : rows.length === 0 ? (
                    <p className="mt-4 text-gray-600 dark:text-gray-400">
                        No DQ reports found.
                    </p>
                ) : (
                    <div className="mt-4 overflow-x-auto">
                        <table className="min-w-full text-sm">
                            <thead>
                                <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                                    <th className="py-2 pr-4">Status</th>
                                    <th className="py-2 pr-4">Dataset</th>
                                    <th className="py-2 pr-4">Run Time</th>
                                    <th className="py-2 pr-4">Key</th>
                                    <th className="py-2 pr-4">Report</th>
                                </tr>
                            </thead>
                            <tbody className="text-gray-800 dark:text-gray-200">
                                {rows.map((r) => {
                                    const dataset =
                                        r.dataset || guessDataset(r.key) || "—";
                                    const status =
                                        r.passed == null
                                            ? "unknown"
                                            : r.passed
                                            ? "pass"
                                            : "fail";

                                    return (
                                        <tr
                                            key={r.key}
                                            className="border-b border-gray-200 dark:border-gray-700"
                                        >
                                            <td className="py-2 pr-4">
                                                {status === "pass" ? (
                                                    <span className="text-green-700 dark:text-green-300 font-medium">
                                                        PASS
                                                    </span>
                                                ) : status === "fail" ? (
                                                    <span className="text-red-700 dark:text-red-300 font-medium">
                                                        FAIL
                                                    </span>
                                                ) : (
                                                    <span className="text-gray-500 dark:text-gray-400">
                                                        —
                                                    </span>
                                                )}
                                            </td>
                                            <td className="py-2 pr-4">
                                                {dataset}
                                            </td>
                                            <td className="py-2 pr-4 whitespace-nowrap">
                                                {r.run_time
                                                    ? new Date(
                                                          r.run_time
                                                      ).toLocaleString()
                                                    : "—"}
                                            </td>
                                            <td className="py-2 pr-4 font-mono text-xs">
                                                {r.key}
                                            </td>
                                            <td className="py-2 pr-4">
                                                {r.report_uri ? (
                                                    <a
                                                        href={r.report_uri}
                                                        target="_blank"
                                                        rel="noreferrer"
                                                        className="text-primary-600 dark:text-primary-400 hover:underline"
                                                    >
                                                        Open
                                                    </a>
                                                ) : (
                                                    "—"
                                                )}
                                            </td>
                                        </tr>
                                    );
                                })}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>
        </div>
    );
}
