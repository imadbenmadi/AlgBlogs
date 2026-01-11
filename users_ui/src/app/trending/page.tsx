"use client";

import { useQuery } from "@tanstack/react-query";
import { trendsApi } from "@/lib/api";
import Link from "next/link";
import { Flame, MapPin } from "lucide-react";
import { WILAYAS } from "@/types";

export default function TrendingPage() {
    const {
        data: trending,
        isLoading,
        error,
    } = useQuery({
        queryKey: ["trending", "page"],
        queryFn: () => trendsApi.getTrending({ limit: 50 }),
    });

    return (
        <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
            <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
                <div className="flex items-center gap-2 mb-6">
                    <Flame className="w-6 h-6 text-orange-500" />
                    <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
                        Trending
                    </h1>
                </div>

                {isLoading ? (
                    <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
                        <p className="text-gray-600 dark:text-gray-400">
                            Loading trends...
                        </p>
                    </div>
                ) : error ? (
                    <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-xl p-6">
                        <p className="text-red-700 dark:text-red-300">
                            Failed to load trends.
                        </p>
                    </div>
                ) : trending && trending.length > 0 ? (
                    <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 overflow-hidden">
                        <ul className="divide-y divide-gray-200 dark:divide-gray-700">
                            {trending.map((topic, idx) => (
                                <li key={topic.topic_id}>
                                    <Link
                                        href={`/topics/${topic.topic_id}`}
                                        className="block p-4 hover:bg-gray-50 dark:hover:bg-gray-700 transition"
                                    >
                                        <div className="flex items-start justify-between gap-4">
                                            <div className="min-w-0">
                                                <div className="flex items-center gap-3">
                                                    <span className="w-7 h-7 flex items-center justify-center rounded-full bg-primary-100 dark:bg-primary-900 text-primary-600 dark:text-primary-400 text-sm font-bold">
                                                        {idx + 1}
                                                    </span>
                                                    <h2 className="font-semibold text-gray-900 dark:text-white truncate">
                                                        {topic.topic_name}
                                                    </h2>
                                                </div>
                                                <div className="mt-2 flex flex-wrap items-center gap-2 text-sm">
                                                    <span
                                                        className={`px-2 py-0.5 text-xs rounded-full ${
                                                            topic.trend_type ===
                                                            "event"
                                                                ? "bg-purple-100 dark:bg-purple-900/30 text-purple-600 dark:text-purple-400"
                                                                : "bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400"
                                                        }`}
                                                    >
                                                        {topic.trend_type ===
                                                        "event"
                                                            ? "Event"
                                                            : "Organic"}
                                                    </span>
                                                    {topic.wilaya_id ? (
                                                        <span className="flex items-center text-xs text-gray-500 dark:text-gray-400">
                                                            <MapPin className="w-3 h-3 mr-1" />
                                                            {
                                                                WILAYAS[
                                                                    topic
                                                                        .wilaya_id
                                                                ]
                                                            }
                                                        </span>
                                                    ) : null}
                                                    <span className="text-xs text-gray-500 dark:text-gray-400">
                                                        {topic.post_count} posts
                                                    </span>
                                                </div>
                                            </div>
                                            <div className="text-sm text-gray-500 dark:text-gray-400 shrink-0">
                                                Score:{" "}
                                                {Math.round(topic.trend_score)}
                                            </div>
                                        </div>
                                    </Link>
                                </li>
                            ))}
                        </ul>
                    </div>
                ) : (
                    <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
                        <p className="text-gray-600 dark:text-gray-400">
                            No trending topics yet.
                        </p>
                    </div>
                )}
            </div>
        </div>
    );
}
