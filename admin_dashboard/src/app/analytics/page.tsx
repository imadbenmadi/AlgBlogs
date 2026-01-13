"use client";

import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";

type AnalyticsOverview = {
    window_hours: number;
    total_events: number;
    active_users: number;
    events_by_name: Record<string, number>;
};

type AnalyticsAdoption = {
    window_hours: number;
    since: string;
    adoption: Record<string, { events: number; users: number }>;
};

type AnalyticsModeration = {
    window_hours: number;
    since: string;
    events_by_name: Record<string, number>;
};

export default function AnalyticsPage() {
    const overviewQuery = useQuery({
        queryKey: ["admin", "analytics", "overview"],
        queryFn: async () => {
            const res = await adminApi.get<AnalyticsOverview>(
                "/admin/analytics/overview",
                { params: { window_hours: 24 } }
            );
            return res.data;
        },
        retry: false,
    });

    const adoptionQuery = useQuery({
        queryKey: ["admin", "analytics", "adoption"],
        queryFn: async () => {
            const res = await adminApi.get<AnalyticsAdoption>(
                "/admin/analytics/adoption",
                { params: { window_hours: 24 } }
            );
            return res.data;
        },
        retry: false,
    });

    const moderationQuery = useQuery({
        queryKey: ["admin", "analytics", "moderation"],
        queryFn: async () => {
            const res = await adminApi.get<AnalyticsModeration>(
                "/admin/analytics/moderation",
                { params: { window_hours: 24 } }
            );
            return res.data;
        },
        retry: false,
    });

    const topEvents = useMemo(() => {
        const data = overviewQuery.data;
        if (!data?.events_by_name) return [] as Array<[string, number]>;
        return Object.entries(data.events_by_name).slice(0, 25);
    }, [overviewQuery.data]);

    const topAdoption = useMemo(() => {
        const data = adoptionQuery.data;
        const entries = data?.adoption ? Object.entries(data.adoption) : [];
        return entries
            .sort((a, b) => (b[1]?.events || 0) - (a[1]?.events || 0))
            .slice(0, 20);
    }, [adoptionQuery.data]);

    const topModeration = useMemo(() => {
        const data = moderationQuery.data;
        const entries = data?.events_by_name
            ? Object.entries(data.events_by_name)
            : [];
        return entries.sort((a, b) => (b[1] || 0) - (a[1] || 0)).slice(0, 20);
    }, [moderationQuery.data]);

    return (
        <div className="p-8 space-y-6">
            <div>
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                    Analytics
                </h1>
                <p className="text-gray-600 dark:text-gray-400 mt-2">
                    Unified product analytics based on canonical events.
                </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                    <div className="text-sm text-gray-600 dark:text-gray-400">
                        Events (24h)
                    </div>
                    <div className="mt-2 text-3xl font-bold text-gray-900 dark:text-white">
                        {overviewQuery.data?.total_events ?? "—"}
                    </div>
                </div>

                <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                    <div className="text-sm text-gray-600 dark:text-gray-400">
                        Active users (24h)
                    </div>
                    <div className="mt-2 text-3xl font-bold text-gray-900 dark:text-white">
                        {overviewQuery.data?.active_users ?? "—"}
                    </div>
                </div>

                <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                    <div className="text-sm text-gray-600 dark:text-gray-400">
                        Window
                    </div>
                    <div className="mt-2 text-3xl font-bold text-gray-900 dark:text-white">
                        {overviewQuery.data?.window_hours ?? 24}h
                    </div>
                </div>
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <div className="flex items-center justify-between">
                    <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                        Top events
                    </h2>
                    <button
                        onClick={() => {
                            overviewQuery.refetch();
                            adoptionQuery.refetch();
                            moderationQuery.refetch();
                        }}
                        className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Refresh
                    </button>
                </div>

                {overviewQuery.isLoading ? (
                    <p className="mt-4 text-gray-600 dark:text-gray-400">
                        Loading...
                    </p>
                ) : overviewQuery.isError ? (
                    <p className="mt-4 text-red-600">
                        Failed to load analytics.
                    </p>
                ) : topEvents.length === 0 ? (
                    <p className="mt-4 text-gray-600 dark:text-gray-400">
                        No events recorded yet.
                    </p>
                ) : (
                    <div className="mt-4 overflow-x-auto">
                        <table className="min-w-full text-sm">
                            <thead>
                                <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                                    <th className="py-2 pr-4">Event</th>
                                    <th className="py-2 pr-4">Count</th>
                                </tr>
                            </thead>
                            <tbody className="text-gray-800 dark:text-gray-200">
                                {topEvents.map(([name, count]) => (
                                    <tr
                                        key={name}
                                        className="border-b border-gray-200 dark:border-gray-700"
                                    >
                                        <td className="py-2 pr-4 font-mono text-xs">
                                            {name}
                                        </td>
                                        <td className="py-2 pr-4">{count}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                    <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                        Feature adoption (24h)
                    </h2>
                    {adoptionQuery.isLoading ? (
                        <p className="mt-4 text-gray-600 dark:text-gray-400">
                            Loading...
                        </p>
                    ) : adoptionQuery.isError ? (
                        <p className="mt-4 text-red-600">
                            Failed to load adoption.
                        </p>
                    ) : topAdoption.length === 0 ? (
                        <p className="mt-4 text-gray-600 dark:text-gray-400">
                            No adoption data yet.
                        </p>
                    ) : (
                        <div className="mt-4 overflow-x-auto">
                            <table className="min-w-full text-sm">
                                <thead>
                                    <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                                        <th className="py-2 pr-4">Event</th>
                                        <th className="py-2 pr-4">Events</th>
                                        <th className="py-2 pr-4">Users</th>
                                    </tr>
                                </thead>
                                <tbody className="text-gray-800 dark:text-gray-200">
                                    {topAdoption.map(([name, v]) => (
                                        <tr
                                            key={name}
                                            className="border-b border-gray-200 dark:border-gray-700"
                                        >
                                            <td className="py-2 pr-4 font-mono text-xs">
                                                {name}
                                            </td>
                                            <td className="py-2 pr-4">
                                                {v?.events ?? 0}
                                            </td>
                                            <td className="py-2 pr-4">
                                                {v?.users ?? 0}
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    )}
                </div>

                <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                    <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                        Moderation signals (24h)
                    </h2>
                    {moderationQuery.isLoading ? (
                        <p className="mt-4 text-gray-600 dark:text-gray-400">
                            Loading...
                        </p>
                    ) : moderationQuery.isError ? (
                        <p className="mt-4 text-red-600">
                            Failed to load moderation KPIs.
                        </p>
                    ) : topModeration.length === 0 ? (
                        <p className="mt-4 text-gray-600 dark:text-gray-400">
                            No moderation events yet.
                        </p>
                    ) : (
                        <div className="mt-4 overflow-x-auto">
                            <table className="min-w-full text-sm">
                                <thead>
                                    <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                                        <th className="py-2 pr-4">Event</th>
                                        <th className="py-2 pr-4">Count</th>
                                    </tr>
                                </thead>
                                <tbody className="text-gray-800 dark:text-gray-200">
                                    {topModeration.map(([name, count]) => (
                                        <tr
                                            key={name}
                                            className="border-b border-gray-200 dark:border-gray-700"
                                        >
                                            <td className="py-2 pr-4 font-mono text-xs">
                                                {name}
                                            </td>
                                            <td className="py-2 pr-4">
                                                {count}
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
