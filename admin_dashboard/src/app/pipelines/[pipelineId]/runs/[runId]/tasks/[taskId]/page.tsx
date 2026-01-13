"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";
import { useState } from "react";

export default function TaskLogPage({
    params,
}: {
    params: { pipelineId: string; runId: string; taskId: string };
}) {
    const { pipelineId, runId, taskId } = params;
    const [tryNumber, setTryNumber] = useState(1);

    const logQuery = useQuery({
        queryKey: [
            "pipeline",
            pipelineId,
            "run",
            runId,
            "task",
            taskId,
            tryNumber,
        ],
        queryFn: async () => {
            const res = await adminApi.get(
                `/admin/pipelines/${encodeURIComponent(
                    pipelineId
                )}/runs/${encodeURIComponent(runId)}/tasks/${encodeURIComponent(
                    taskId
                )}/logs`,
                { params: { try_number: tryNumber } }
            );
            return res.data as {
                task_id: string;
                try_number: number;
                content: string;
            };
        },
        retry: false,
    });

    return (
        <div className="space-y-6">
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <div className="flex items-center justify-between gap-4">
                    <div>
                        <h1 className="text-xl font-semibold text-gray-900 dark:text-white">
                            Task Logs
                        </h1>
                        <p className="mt-1 text-sm text-gray-600 dark:text-gray-400">
                            Pipeline:{" "}
                            <span className="font-mono">{pipelineId}</span> ·
                            Run: <span className="font-mono">{runId}</span> ·
                            Task: <span className="font-mono">{taskId}</span>
                        </p>
                    </div>
                    <Link
                        href={`/pipelines/${encodeURIComponent(
                            pipelineId
                        )}/runs/${encodeURIComponent(runId)}`}
                        className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Back
                    </Link>
                </div>

                <div className="mt-4 flex items-center gap-3">
                    <label className="text-sm font-medium text-gray-700 dark:text-gray-300">
                        Try
                    </label>
                    <input
                        type="number"
                        min={1}
                        value={tryNumber}
                        onChange={(e) =>
                            setTryNumber(Number(e.target.value) || 1)
                        }
                        className="w-28 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-gray-900 dark:text-white"
                    />
                    <button
                        onClick={() => logQuery.refetch()}
                        className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Refresh
                    </button>
                </div>
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                {logQuery.isLoading ? (
                    <p className="text-gray-600 dark:text-gray-400">
                        Loading...
                    </p>
                ) : logQuery.isError ? (
                    <p className="text-red-600">
                        Failed to load logs. If Airflow is offline, logs are
                        unavailable.
                    </p>
                ) : (
                    <pre className="whitespace-pre-wrap break-words text-xs text-gray-900 dark:text-gray-100 bg-gray-50 dark:bg-gray-900/40 border border-gray-200 dark:border-gray-700 rounded-lg p-4 overflow-auto max-h-[70vh]">
                        {logQuery.data?.content || "(empty)"}
                    </pre>
                )}
            </div>
        </div>
    );
}
