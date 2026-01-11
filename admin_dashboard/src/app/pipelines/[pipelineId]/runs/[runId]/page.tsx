"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";

type TaskInstance = {
    task_id: string;
    state?: string | null;
    try_number?: number | null;
    start_date?: string | null;
    end_date?: string | null;
    duration?: number | null;
};

export default function PipelineRunDetailPage({
    params,
}: {
    params: { pipelineId: string; runId: string };
}) {
    const { pipelineId, runId } = params;

    const detailQuery = useQuery({
        queryKey: ["pipeline", pipelineId, "run", runId],
        queryFn: async () => {
            const res = await adminApi.get(
                `/admin/pipelines/${encodeURIComponent(
                    pipelineId
                )}/runs/${encodeURIComponent(runId)}`
            );
            return res.data as { run: any; tasks: TaskInstance[] };
        },
        refetchInterval: 15000,
    });

    return (
        <div className="space-y-6">
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <div className="flex items-center justify-between gap-4">
                    <div>
                        <h1 className="text-xl font-semibold text-gray-900 dark:text-white">
                            Run:{" "}
                            <span className="font-mono text-base">{runId}</span>
                        </h1>
                        <p className="mt-1 text-sm text-gray-600 dark:text-gray-400">
                            Pipeline:{" "}
                            <span className="font-mono">{pipelineId}</span>
                        </p>
                    </div>
                    <Link
                        href={`/pipelines/${encodeURIComponent(pipelineId)}`}
                        className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Back
                    </Link>
                </div>

                {detailQuery.isLoading ? (
                    <p className="mt-4 text-gray-600 dark:text-gray-400">
                        Loading...
                    </p>
                ) : detailQuery.isError ? (
                    <p className="mt-4 text-red-600">
                        Failed to load run details. Is Airflow reachable?
                    </p>
                ) : detailQuery.data?.run ? (
                    <div className="mt-4 text-sm text-gray-700 dark:text-gray-300 grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <div>
                            <span className="font-medium">State:</span>{" "}
                            {String(
                                detailQuery.data.run?.state || ""
                            ).toUpperCase()}
                        </div>
                        <div>
                            <span className="font-medium">Start:</span>{" "}
                            {detailQuery.data.run?.start_date
                                ? new Date(
                                      detailQuery.data.run.start_date
                                  ).toLocaleString()
                                : ""}
                        </div>
                        <div>
                            <span className="font-medium">End:</span>{" "}
                            {detailQuery.data.run?.end_date
                                ? new Date(
                                      detailQuery.data.run.end_date
                                  ).toLocaleString()
                                : ""}
                        </div>
                        <div>
                            <span className="font-medium">Execution:</span>{" "}
                            {detailQuery.data.run?.execution_date
                                ? new Date(
                                      detailQuery.data.run.execution_date
                                  ).toLocaleString()
                                : ""}
                        </div>
                    </div>
                ) : null}
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                    Tasks
                </h2>

                {detailQuery.data?.tasks?.length ? (
                    <div className="mt-4 overflow-x-auto">
                        <table className="min-w-full text-sm">
                            <thead>
                                <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                                    <th className="py-2 pr-4">Task</th>
                                    <th className="py-2 pr-4">State</th>
                                    <th className="py-2 pr-4">Try</th>
                                    <th className="py-2 pr-4">Duration</th>
                                    <th className="py-2 pr-4">Logs</th>
                                </tr>
                            </thead>
                            <tbody className="text-gray-900 dark:text-white">
                                {detailQuery.data.tasks.map((t) => (
                                    <tr
                                        key={t.task_id}
                                        className="border-b border-gray-100 dark:border-gray-700/60"
                                    >
                                        <td className="py-2 pr-4 font-mono text-xs">
                                            {t.task_id}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {String(
                                                t.state || ""
                                            ).toUpperCase()}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {t.try_number ?? ""}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {t.duration != null
                                                ? `${t.duration}s`
                                                : ""}
                                        </td>
                                        <td className="py-2 pr-4">
                                            <Link
                                                href={`/pipelines/${encodeURIComponent(
                                                    pipelineId
                                                )}/runs/${encodeURIComponent(
                                                    runId
                                                )}/tasks/${encodeURIComponent(
                                                    t.task_id
                                                )}`}
                                                className="text-primary-500 hover:text-primary-600 font-medium"
                                            >
                                                View logs
                                            </Link>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                ) : (
                    <p className="mt-3 text-gray-600 dark:text-gray-400">
                        No task instances found.
                    </p>
                )}
            </div>
        </div>
    );
}
