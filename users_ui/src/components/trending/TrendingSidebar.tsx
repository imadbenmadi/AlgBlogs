"use client";

import { useQuery } from "@tanstack/react-query";
import { trendsApi } from "@/lib/api";
import { TrendingUp, Flame, MapPin } from "lucide-react";
import Link from "next/link";
import { WILAYAS } from "@/types";

export function TrendingSidebar() {
    const { data: trending, isLoading } = useQuery({
        queryKey: ["trending"],
        queryFn: () => trendsApi.getTrending({ limit: 10 }),
    });

    return (
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 sticky top-20">
            <div className="p-6">
                <div className="flex items-center space-x-2 mb-6">
                    <Flame className="w-5 h-5 text-orange-500" />
                    <h2 className="text-xl font-bold text-gray-900 dark:text-white">
                        Trending Now
                    </h2>
                </div>

                {isLoading ? (
                    <div className="space-y-4">
                        {[...Array(5)].map((_, i) => (
                            <div key={i} className="animate-pulse">
                                <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded mb-2"></div>
                                <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded w-2/3"></div>
                            </div>
                        ))}
                    </div>
                ) : trending && trending.length > 0 ? (
                    <div className="space-y-4">
                        {trending.map((topic, index) => (
                            <Link
                                key={topic.topic_id}
                                href={`/topics/${topic.topic_id}`}
                                className="block group"
                            >
                                <div className="flex items-start space-x-3 p-3 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 transition">
                                    <span className="flex-shrink-0 w-6 h-6 flex items-center justify-center rounded-full bg-primary-100 dark:bg-primary-900 text-primary-600 dark:text-primary-400 text-sm font-bold">
                                        {index + 1}
                                    </span>
                                    <div className="flex-1 min-w-0">
                                        <h3 className="font-semibold text-gray-900 dark:text-white group-hover:text-primary-500 transition truncate">
                                            {topic.topic_name}
                                        </h3>
                                        <div className="flex items-center space-x-2 mt-1">
                                            <span
                                                className={`px-2 py-0.5 text-xs rounded-full ${
                                                    topic.trend_type === "event"
                                                        ? "bg-purple-100 dark:bg-purple-900/30 text-purple-600 dark:text-purple-400"
                                                        : "bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400"
                                                }`}
                                            >
                                                {topic.trend_type === "event"
                                                    ? "Event"
                                                    : "Organic"}
                                            </span>
                                            {topic.wilaya_id && (
                                                <span className="flex items-center text-xs text-gray-500 dark:text-gray-400">
                                                    <MapPin className="w-3 h-3 mr-1" />
                                                    {WILAYAS[topic.wilaya_id]}
                                                </span>
                                            )}
                                        </div>
                                        <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
                                            {topic.post_count} posts
                                        </p>
                                    </div>
                                    <TrendingUp className="w-5 h-5 text-orange-500 flex-shrink-0" />
                                </div>
                            </Link>
                        ))}
                    </div>
                ) : (
                    <p className="text-gray-500 dark:text-gray-400 text-sm text-center py-4">
                        No trending topics yet
                    </p>
                )}

                <Link
                    href="/trending"
                    className="block mt-6 text-center text-primary-500 hover:text-primary-600 font-medium text-sm"
                >
                    View all trends →
                </Link>
            </div>
        </div>
    );
}
