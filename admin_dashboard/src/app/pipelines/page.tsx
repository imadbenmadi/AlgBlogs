"use client";

import { useMemo, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";
import Link from "next/link";

type PipelineRun = {
    run_id: string;
    pipeline_name: string;
    status: "SUCCESS" | "RUNNING" | "FAILED" | string;
    start_time: string;
    duration_seconds: number;
};

type Pipeline = {
    pipeline_id: string;
    description?: string | null;
    is_paused?: boolean | null;
    tags?: any[];
    source?: string;
    schedule_interval?: string | null;
    timetable_description?: string | null;
    next_dagrun?: string | null;
};

export default function PipelinesPage() {
    const [pipelineName, setPipelineName] = useState(
        "algblogs_daily_batch_pipeline"
    );
    const [triggerMessage, setTriggerMessage] = useState<string | null>(null);

    const pipelinesQuery = useQuery({
        queryKey: ["pipelines"],
        queryFn: async () => {
            const res = await adminApi.get("/admin/pipelines");
            return res.data as { pipelines: Pipeline[] };
        },
        staleTime: 30000,
    });

    const configQuery = useQuery({
        queryKey: ["admin", "config"],
        queryFn: async () => {
            const res = await adminApi.get("/admin/config");
            return res.data as {
                airflow_available: boolean;
                airflow_api_url: string;
                data_backend: string;
                s3_bucket?: string | null;
            };
        },
        staleTime: 30000,
        retry: false,
    });

    const pipelineOptions = useMemo(() => {
        const fromApi = pipelinesQuery.data?.pipelines
            ?.map((p) => p.pipeline_id)
            .filter(Boolean);
        if (fromApi && fromApi.length > 0) return fromApi;
        return ["algblogs_daily_batch_pipeline", "algblogs_backfill_pipeline"];
    }, [pipelinesQuery.data]);

    const selectedPipeline = useMemo(() => {
        const pipelines = pipelinesQuery.data?.pipelines || [];
        return pipelines.find((p) => p.pipeline_id === pipelineName) || null;
    }, [pipelinesQuery.data, pipelineName]);

    const runsQuery = useQuery({
        queryKey: ["pipeline-runs"],
        queryFn: async () => {
            const res = await adminApi.get("/admin/pipelines/runs", {
                params: { limit: 20 },
            });
            return res.data as { runs: PipelineRun[] };
        },
        refetchInterval: 15000,
    });

    const triggerMutation = useMutation({
        mutationFn: async () => {
            const res = await adminApi.post("/admin/pipelines/trigger", {
                pipeline_name: pipelineName,
                params: {},
            });
            return res.data as {
                success: boolean;
                message: string;
                run_id: string;
            };
        },
        onSuccess: (data: {
            success: boolean;
            message: string;
            run_id: string;
        }) => {
            setTriggerMessage(`${data.message} (run_id: ${data.run_id})`);
            runsQuery.refetch();
        },
        onError: (err: any) => {
            setTriggerMessage(
                err?.response?.data?.detail || "Failed to trigger pipeline"
            );
        },
    });

    return (
        <div className="space-y-6">
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <h1 className="text-xl font-semibold text-gray-900 dark:text-white">
                    Pipeline Control
                </h1>
                <p className="mt-1 text-sm text-gray-600 dark:text-gray-400">
                    Trigger pipelines and monitor recent runs.
                </p>

                <div className="mt-3 text-sm text-gray-700 dark:text-gray-300">
                    Airflow:{" "}
                    {configQuery.data?.airflow_available ? (
                        <span className="text-green-700 dark:text-green-300 font-medium">
                            Connected
                        </span>
                    ) : (
                        <span className="text-yellow-700 dark:text-yellow-300 font-medium">
                            Offline (fallback mode)
                        </span>
                    )}
                    {configQuery.data?.airflow_api_url ? (
                        <span className="text-gray-500 dark:text-gray-400">
                            {" "}
                            ({configQuery.data.airflow_api_url})
                        </span>
                    ) : null}
                </div>

                <div className="mt-6 grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
                    <div>
                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                            Pipeline
                        </label>
                        <select
                            value={pipelineName}
                            onChange={(e) => setPipelineName(e.target.value)}
                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                        >
                            {pipelineOptions.map((p) => (
                                <option key={p} value={p}>
                                    {p}
                                </option>
                            ))}
                        </select>
                        {pipelinesQuery.isError ? (
                            <p className="mt-2 text-xs text-yellow-700 dark:text-yellow-300">
                                Using fallback pipeline list (Airflow may be
                                offline).
                            </p>
                        ) : null}

                        {selectedPipeline ? (
                            <div className="mt-2 text-xs text-gray-600 dark:text-gray-400 space-y-1">
                                <div>
                                    Schedule:{" "}
                                    <span className="font-medium">
                                        {selectedPipeline.timetable_description ||
                                            selectedPipeline.schedule_interval ||
                                            "—"}
                                    </span>
                                </div>
                                <div>
                                    Status:{" "}
                                    <span className="font-medium">
                                        {selectedPipeline.is_paused
                                            ? "Paused"
                                            : "Active"}
                                    </span>
                                    {selectedPipeline.next_dagrun ? (
                                        <span>
                                            {" "}
                                            · Next:{" "}
                                            {new Date(
                                                selectedPipeline.next_dagrun
                                            ).toLocaleString()}
                                        </span>
                                    ) : null}
                                </div>
                            </div>
                        ) : null}
                    </div>

                    <button
                        onClick={() => {
                            setTriggerMessage(null);
                            triggerMutation.mutate();
                        }}
                        disabled={triggerMutation.isPending}
                        className="md:col-span-2 w-full rounded-lg bg-primary-500 px-4 py-2 text-white font-medium hover:bg-primary-600 transition disabled:opacity-60"
                    >
                        {triggerMutation.isPending
                            ? "Triggering..."
                            : "Trigger Pipeline"}
                    </button>
                </div>

                {triggerMessage && (
                    <div className="mt-4 rounded-lg border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900/30 p-3 text-sm text-gray-800 dark:text-gray-200">
                        {triggerMessage}
                    </div>
                )}

                <div className="mt-4 text-sm text-gray-600 dark:text-gray-400">
                    Tip: open{" "}
                    <Link
                        href={`/pipelines/${encodeURIComponent(pipelineName)}`}
                        className="text-primary-500 hover:text-primary-600 font-medium"
                    >
                        pipeline details
                    </Link>{" "}
                    to view runs and task logs.
                </div>

                <div className="mt-4 rounded-lg border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900/30 p-4">
                    <div className="text-sm font-semibold text-gray-900 dark:text-white">
                        Output dashboards
                    </div>
                    <div className="mt-2 flex flex-wrap gap-3 text-sm">
                        <Link
                            href="/trends"
                            className="text-primary-500 hover:text-primary-600 font-medium"
                        >
                            Trends
                        </Link>
                        <Link
                            href="/emotion"
                            className="text-primary-500 hover:text-primary-600 font-medium"
                        >
                            Emotion
                        </Link>
                        <Link
                            href="/community-health"
                            className="text-primary-500 hover:text-primary-600 font-medium"
                        >
                            Community Health
                        </Link>
                        <Link
                            href="/moderation"
                            className="text-primary-500 hover:text-primary-600 font-medium"
                        >
                            Moderation
                        </Link>
                    </div>
                    <div className="mt-2 text-xs text-gray-600 dark:text-gray-400">
                        Run the pipeline, then check these pages for curated
                        results.
                    </div>
                </div>
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <div className="flex items-center justify-between">
                    <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                        Recent Runs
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
                    <p className="mt-4 text-red-600">Failed to load runs.</p>
                ) : (
                    <div className="mt-4 overflow-x-auto">
                        <table className="min-w-full text-sm">
                            <thead>
                                <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                                    <th className="py-2 pr-4">Pipeline</th>
                                    <th className="py-2 pr-4">Status</th>
                                    <th className="py-2 pr-4">Start</th>
                                    <th className="py-2 pr-4">Duration</th>
                                    <th className="py-2 pr-4">Run ID</th>
                                </tr>
                            </thead>
                            <tbody className="text-gray-900 dark:text-white">
                                {runsQuery.data?.runs?.map(
                                    (run: PipelineRun) => (
                                        <tr
                                            key={run.run_id}
                                            className="border-b border-gray-100 dark:border-gray-700/60"
                                        >
                                            <td className="py-2 pr-4">
                                                <Link
                                                    href={`/pipelines/${encodeURIComponent(
                                                        run.pipeline_name
                                                    )}`}
                                                    className="text-primary-500 hover:text-primary-600 font-medium"
                                                >
                                                    {run.pipeline_name}
                                                </Link>
                                            </td>
                                            <td className="py-2 pr-4">
                                                <span
                                                    className={`px-2 py-0.5 rounded-full text-xs ${
                                                        run.status === "SUCCESS"
                                                            ? "bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300"
                                                            : run.status ===
                                                              "FAILED"
                                                            ? "bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-300"
                                                            : "bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 dark:text-yellow-300"
                                                    }`}
                                                >
                                                    {run.status}
                                                </span>
                                            </td>
                                            <td className="py-2 pr-4">
                                                {new Date(
                                                    run.start_time
                                                ).toLocaleString()}
                                            </td>
                                            <td className="py-2 pr-4">
                                                {run.duration_seconds}s
                                            </td>
                                            <td className="py-2 pr-4 font-mono text-xs text-gray-700 dark:text-gray-300">
                                                <Link
                                                    href={`/pipelines/${encodeURIComponent(
                                                        run.pipeline_name
                                                    )}/runs/${encodeURIComponent(
                                                        run.run_id
                                                    )}`}
                                                    className="hover:underline"
                                                >
                                                    {run.run_id}
                                                </Link>
                                            </td>
                                        </tr>
                                    )
                                )}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>
        </div>
    );
}
