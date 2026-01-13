"use client";

import { useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";
import { useRouter } from "next/navigation";

export default function SettingsPage() {
    const router = useRouter();

    const configQuery = useQuery({
        queryKey: ["admin", "config"],
        queryFn: async () => {
            const res = await adminApi.get("/admin/config");
            return res.data as {
                data_backend: string;
                s3_bucket?: string | null;
                databricks_host?: string | null;
                airflow_api_url: string;
                airflow_available: boolean;
            };
        },
        retry: false,
        refetchInterval: 30000,
    });

    const logout = () => {
        localStorage.removeItem("admin_token");
        window.dispatchEvent(new Event("admin_token_changed"));
        router.push("/login");
    };

    return (
        <div className="p-8 space-y-6">
            <div>
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                    Settings
                </h1>
                <p className="text-gray-600 dark:text-gray-400 mt-2">
                    Environment-based configuration and admin session.
                </p>
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                    Runtime configuration
                </h2>
                {configQuery.isLoading ? (
                    <p className="mt-3 text-gray-600 dark:text-gray-400">
                        Loading...
                    </p>
                ) : configQuery.isError ? (
                    <p className="mt-3 text-red-600">Failed to load config.</p>
                ) : configQuery.data ? (
                    <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                        <div className="rounded-lg border border-gray-200 dark:border-gray-700 p-4">
                            <div className="text-gray-600 dark:text-gray-400">
                                Data backend
                            </div>
                            <div className="mt-1 font-medium text-gray-900 dark:text-white">
                                {configQuery.data.data_backend}
                            </div>
                        </div>
                        <div className="rounded-lg border border-gray-200 dark:border-gray-700 p-4">
                            <div className="text-gray-600 dark:text-gray-400">
                                S3 bucket
                            </div>
                            <div className="mt-1 font-medium text-gray-900 dark:text-white">
                                {configQuery.data.s3_bucket || "—"}
                            </div>
                        </div>
                        <div className="rounded-lg border border-gray-200 dark:border-gray-700 p-4">
                            <div className="text-gray-600 dark:text-gray-400">
                                Databricks host
                            </div>
                            <div className="mt-1 font-medium text-gray-900 dark:text-white break-all">
                                {configQuery.data.databricks_host || "—"}
                            </div>
                        </div>
                        <div className="rounded-lg border border-gray-200 dark:border-gray-700 p-4">
                            <div className="text-gray-600 dark:text-gray-400">
                                Airflow
                            </div>
                            <div className="mt-1 font-medium text-gray-900 dark:text-white">
                                {configQuery.data.airflow_available
                                    ? "Connected"
                                    : "Offline (fallback mode)"}
                            </div>
                            <div className="mt-1 text-gray-600 dark:text-gray-400 break-all">
                                {configQuery.data.airflow_api_url}
                            </div>
                        </div>
                    </div>
                ) : null}

                <div className="mt-4 text-xs text-gray-600 dark:text-gray-400">
                    If Airflow is offline, pipeline triggering and run history
                    will use fallback mode.
                </div>
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <button
                    onClick={logout}
                    className="px-4 py-2 rounded-lg bg-gray-900 text-white dark:bg-white dark:text-gray-900"
                >
                    Sign out
                </button>
            </div>
        </div>
    );
}
