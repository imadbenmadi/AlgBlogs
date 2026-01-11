"use client";

import Link from "next/link";
import { useMutation, useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";
import { useMemo, useState } from "react";

type RunRow = {
    run_id: string;
    pipeline_name: string;
    status: string;
    start_time?: string;
    end_time?: string;
};

export default function PipelineDetailPage({
    params,
}: {
    params: { pipelineId: string };
}) {
    const pipelineId = params.pipelineId;
    const [triggerMessage, setTriggerMessage] = useState<string | null>(null);

    const runsQuery = useQuery({
        queryKey: ["pipeline", pipelineId, "runs"],
        queryFn: async () => {
            const res = await adminApi.get(
                `/admin/pipelines/${encodeURIComponent(pipelineId)}/runs`,
                { params: { limit: 50 } }
            );
            return res.data as { runs: RunRow[] };
        },
        refetchInterval: 15000,
    });

    const triggerMutation = useMutation({
        mutationFn: async () => {
            const res = await adminApi.post("/admin/pipelines/trigger", {
                pipeline_name: pipelineId,
                params: {},
            });
            return res.data as {
                success: boolean;
                message: string;
                run_id: string;
            };
        },
        onSuccess: (data) => {
            setTriggerMessage(`${data.message} (run_id: ${data.run_id})`);
            runsQuery.refetch();
        },
        onError: (err: any) => {
            setTriggerMessage(
                err?.response?.data?.detail || "Failed to trigger pipeline"
            );
        },
    });

    const sortedRuns = useMemo(() => {
        const runs = runsQuery.data?.runs || [];
        return [...runs].sort((a, b) =>
            String(b.start_time || "").localeCompare(String(a.start_time || ""))
        );
    }, [runsQuery.data]);

    return (
        <div className="space-y-6">
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <div className="flex items-center justify-between gap-4">
                    <div>
                        <h1 className="text-xl font-semibold text-gray-900 dark:text-white">
                            Pipeline:{" "}
                            <span className="font-mono text-base">
                                {pipelineId}
                            </span>
                        </h1>
                        <p className="mt-1 text-sm text-gray-600 dark:text-gray-400">
                            View runs and drill into task logs.
                        </p>
                    </div>
                    <div className="flex items-center gap-3">
                        <Link
                            href="/pipelines"
                            className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                        >
                            Back
                        </Link>
                        <button
                            onClick={() => {
                                setTriggerMessage(null);
                                triggerMutation.mutate();
                            }}
                            disabled={triggerMutation.isPending}
                            className="rounded-lg bg-primary-500 px-4 py-2 text-white font-medium hover:bg-primary-600 transition disabled:opacity-60"
                        >
                            {triggerMutation.isPending
                                ? "Triggering..."
                                : "Trigger"}
                        </button>
                    </div>
                </div>

                {triggerMessage ? (
                    <div className="mt-4 rounded-lg border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900/30 p-3 text-sm text-gray-800 dark:text-gray-200">
                        {triggerMessage}
                    </div>
                ) : null}
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <div className="flex items-center justify-between">
                    <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                        Runs
                    </h2>
                    <button
                        onClick={() => runsQuery.refetch()}
                        className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Refresh
                    </button>
                </div>

                {runsQuery.isLoading ? (
                    <p className="mt-4 text-gray-600 dark:text-gray-400">
                        Loading...
                    </p>
                ) : runsQuery.isError ? (
                    <p className="mt-4 text-red-600">
                        Failed to load runs. Is Airflow reachable?
                    </p>
                ) : sortedRuns.length === 0 ? (
                    <p className="mt-4 text-gray-600 dark:text-gray-400">
                        No runs found.
                    </p>
                ) : (
                    <div className="mt-4 overflow-x-auto">
                        <table className="min-w-full text-sm">
                            <thead>
                                <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                                    <th className="py-2 pr-4">Status</th>
                                    <th className="py-2 pr-4">Start</th>
                                    <th className="py-2 pr-4">End</th>
                                    <th className="py-2 pr-4">Run ID</th>
                                </tr>
                            </thead>
                            <tbody className="text-gray-900 dark:text-white">
                                {sortedRuns.map((run) => (
                                    <tr
                                        key={run.run_id}
                                        className="border-b border-gray-100 dark:border-gray-700/60"
                                    >
                                        <td className="py-2 pr-4">
                                            {run.status}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {run.start_time
                                                ? new Date(
                                                      run.start_time
                                                  ).toLocaleString()
                                                : ""}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {run.end_time
                                                ? new Date(
                                                      run.end_time
                                                  ).toLocaleString()
                                                : ""}
                                        </td>
                                        <td className="py-2 pr-4 font-mono text-xs">
                                            <Link
                                                href={`/pipelines/${encodeURIComponent(
                                                    pipelineId
                                                )}/runs/${encodeURIComponent(
                                                    run.run_id
                                                )}`}
                                                className="text-primary-500 hover:text-primary-600 font-medium"
                                            >
                                                {run.run_id}
                                            </Link>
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
