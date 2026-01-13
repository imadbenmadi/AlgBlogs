"use client";

import { useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";

type LoginItem = {
    id: string;
    admin_email: string;
    ip?: string | null;
    user_agent?: string | null;
    success: boolean;
    created_at: string;
};

type Analysis = {
    total_attempts: number;
    successful_attempts: number;
    failed_attempts: number;
    last_success_at?: string | null;
};

export default function ReportsPage() {
    const historyQuery = useQuery({
        queryKey: ["admin", "login-history"],
        queryFn: async () => {
            const res = await adminApi.get<LoginItem[]>(
                "/admin/auth/login-history",
                { params: { limit: 50 } }
            );
            return res.data;
        },
        retry: false,
    });

    const analysisQuery = useQuery({
        queryKey: ["admin", "login-analysis"],
        queryFn: async () => {
            const res = await adminApi.get<Analysis>("/admin/auth/analysis");
            return res.data;
        },
        retry: false,
    });

    return (
        <div className="p-8 space-y-6">
            <div>
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                    Reports
                </h1>
                <p className="text-gray-600 dark:text-gray-400 mt-2">
                    Admin login history and security overview.
                </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-4">
                    <div className="text-sm text-gray-500 dark:text-gray-400">
                        Total attempts
                    </div>
                    <div className="text-2xl font-semibold text-gray-900 dark:text-white">
                        {analysisQuery.data?.total_attempts ?? "—"}
                    </div>
                </div>
                <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-4">
                    <div className="text-sm text-gray-500 dark:text-gray-400">
                        Successful
                    </div>
                    <div className="text-2xl font-semibold text-gray-900 dark:text-white">
                        {analysisQuery.data?.successful_attempts ?? "—"}
                    </div>
                </div>
                <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-4">
                    <div className="text-sm text-gray-500 dark:text-gray-400">
                        Failed
                    </div>
                    <div className="text-2xl font-semibold text-gray-900 dark:text-white">
                        {analysisQuery.data?.failed_attempts ?? "—"}
                    </div>
                </div>
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                    Recent admin logins
                </h2>

                {historyQuery.isLoading ? (
                    <p className="mt-4 text-gray-600 dark:text-gray-400">
                        Loading...
                    </p>
                ) : historyQuery.isError ? (
                    <p className="mt-4 text-red-600">
                        Failed to load login history.
                    </p>
                ) : (
                    <div className="mt-4 overflow-x-auto">
                        <table className="min-w-full text-sm">
                            <thead>
                                <tr className="text-left text-gray-600 dark:text-gray-400">
                                    <th className="py-2 pr-4">Time</th>
                                    <th className="py-2 pr-4">Email</th>
                                    <th className="py-2 pr-4">IP</th>
                                    <th className="py-2 pr-4">Result</th>
                                </tr>
                            </thead>
                            <tbody className="text-gray-800 dark:text-gray-200">
                                {(historyQuery.data || []).map((row) => (
                                    <tr
                                        key={row.id}
                                        className="border-t border-gray-200 dark:border-gray-700"
                                    >
                                        <td className="py-2 pr-4 whitespace-nowrap">
                                            {new Date(
                                                row.created_at
                                            ).toLocaleString()}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {row.admin_email}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {row.ip || "—"}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {row.success ? "SUCCESS" : "FAIL"}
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
