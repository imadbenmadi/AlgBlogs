"use client";

import { useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";
import {
    Activity,
    Database,
    TrendingUp,
    AlertCircle,
    Star,
} from "lucide-react";

export function DashboardOverview() {
    const { data: stats, isLoading } = useQuery({
        queryKey: ["dashboard-stats"],
        queryFn: async () => {
            const response = await adminApi.get("/admin/stats");
            return response.data;
        },
        refetchInterval: 30000, // Refresh every 30s
    });

    if (isLoading) {
        return (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                {[...Array(4)].map((_, i) => (
                    <div
                        key={i}
                        className="bg-white dark:bg-gray-800 rounded-lg p-6 animate-pulse"
                    >
                        <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-1/2 mb-4"></div>
                        <div className="h-8 bg-gray-200 dark:bg-gray-700 rounded w-3/4"></div>
                    </div>
                ))}
            </div>
        );
    }

    const metrics = [
        {
            name: "Total Posts",
            value: stats?.posts_count || 0,
            icon: Database,
            color: "text-blue-600",
            bgColor: "bg-blue-100 dark:bg-blue-900/20",
        },
        {
            name: "Active Users",
            value: stats?.users_count || 0,
            icon: Activity,
            color: "text-green-600",
            bgColor: "bg-green-100 dark:bg-green-900/20",
        },
        {
            name: "Featured Posts",
            value: stats?.featured_count || 0,
            icon: Star,
            color: "text-yellow-700",
            bgColor: "bg-yellow-100 dark:bg-yellow-900/20",
        },
        {
            name: "Trending Topics",
            value: stats?.trending_count || 0,
            icon: TrendingUp,
            color: "text-purple-600",
            bgColor: "bg-purple-100 dark:bg-purple-900/20",
        },
        {
            name: "Pending Moderation",
            value: stats?.moderation_queue || 0,
            icon: AlertCircle,
            color: "text-orange-600",
            bgColor: "bg-orange-100 dark:bg-orange-900/20",
        },
    ];

    return (
        <div className="space-y-6">
            {/* Metrics Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                {metrics.map((metric) => {
                    const Icon = metric.icon;
                    return (
                        <div
                            key={metric.name}
                            className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6"
                        >
                            <div className="flex items-center justify-between">
                                <div>
                                    <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">
                                        {metric.name}
                                    </p>
                                    <p className="text-3xl font-bold text-gray-900 dark:text-white">
                                        {metric.value.toLocaleString()}
                                    </p>
                                </div>
                                <div
                                    className={`w-12 h-12 ${metric.bgColor} rounded-lg flex items-center justify-center`}
                                >
                                    <Icon
                                        className={`w-6 h-6 ${metric.color}`}
                                    />
                                </div>
                            </div>
                        </div>
                    );
                })}
            </div>

            {/* Quick Actions */}
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                    Quick Actions
                </h2>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <a
                        href="/seed"
                        className="flex items-center justify-center px-6 py-3 bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition"
                    >
                        <Database className="w-5 h-5 mr-2" />
                        Seed Data
                    </a>
                    <a
                        href="/pipelines"
                        className="flex items-center justify-center px-6 py-3 bg-green-500 text-white rounded-lg hover:bg-green-600 transition"
                    >
                        <Activity className="w-5 h-5 mr-2" />
                        Run Pipeline
                    </a>
                    <a
                        href="/featured"
                        className="flex items-center justify-center px-6 py-3 bg-yellow-600 text-white rounded-lg hover:bg-yellow-700 transition"
                    >
                        <Star className="w-5 h-5 mr-2" />
                        Feature Post
                    </a>
                </div>
            </div>
        </div>
    );
}
