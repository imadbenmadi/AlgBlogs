"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";
import {
    Database,
    Users,
    FileText,
    MessageCircle,
    AlertCircle,
    CheckCircle,
} from "lucide-react";

interface SeedConfig {
    users: number;
    posts_per_user: number;
    comments_per_post: number;
    engagement_multiplier: number;
}

function toIntOr(value: string, fallback: number): number {
    const n = Number.parseInt(value, 10);
    return Number.isFinite(n) ? n : fallback;
}

function toFloatOr(value: string, fallback: number): number {
    const n = Number.parseFloat(value);
    return Number.isFinite(n) ? n : fallback;
}

function clamp(n: number, min: number, max: number): number {
    return Math.max(min, Math.min(max, n));
}

function formatApiError(err: any): string {
    const detail = err?.response?.data?.detail;
    if (!detail) return err?.message || "An error occurred while seeding data";

    // FastAPI validation errors are typically an array of {loc, msg, type, ...}
    if (Array.isArray(detail)) {
        const msgs = detail
            .map((d) => {
                if (!d) return null;
                const loc = Array.isArray(d.loc) ? d.loc.join(".") : null;
                const msg = typeof d.msg === "string" ? d.msg : JSON.stringify(d);
                return loc ? `${loc}: ${msg}` : msg;
            })
            .filter(Boolean);
        return msgs.length ? msgs.join("; ") : "Validation error";
    }

    if (typeof detail === "string") return detail;
    return JSON.stringify(detail);
}

export function DataSeeder() {
    const [config, setConfig] = useState<SeedConfig>({
        users: 100,
        posts_per_user: 5,
        comments_per_post: 3,
        engagement_multiplier: 2,
    });

    const seedMutation = useMutation({
        mutationFn: async (config: SeedConfig) => {
            const response = await adminApi.post("/admin/seed", config);
            return response.data;
        },
    });

    const handleSeed = () => {
        if (
            confirm(
                `Are you sure you want to generate ${config.users} users with ${
                    config.posts_per_user
                } posts each?\n\nThis will create approximately ${
                    config.users * config.posts_per_user
                } posts and ${
                    config.users *
                    config.posts_per_user *
                    config.comments_per_post
                } comments.`
            )
        ) {
            seedMutation.mutate(config);
        }
    };

    return (
        <div className="space-y-6">
            {/* Configuration Card */}
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-6">
                    Seeding Configuration
                </h2>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    {/* Users */}
                    <div>
                        <label className="flex items-center text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                            <Users className="w-4 h-4 mr-2" />
                            Number of Users
                        </label>
                        <input
                            type="number"
                            min="1"
                            max="1000"
                            value={config.users}
                            onChange={(e) =>
                                setConfig({
                                    ...config,
                                    users: clamp(
                                        toIntOr(e.target.value, config.users),
                                        1,
                                        10000
                                    ),
                                })
                            }
                            className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                        />
                        <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                            Random users across all 58 wilayas
                        </p>
                    </div>

                    {/* Posts per User */}
                    <div>
                        <label className="flex items-center text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                            <FileText className="w-4 h-4 mr-2" />
                            Posts per User
                        </label>
                        <input
                            type="number"
                            min="1"
                            max="20"
                            value={config.posts_per_user}
                            onChange={(e) =>
                                setConfig({
                                    ...config,
                                    posts_per_user:
                                        clamp(
                                            toIntOr(
                                                e.target.value,
                                                config.posts_per_user
                                            ),
                                            1,
                                            50
                                        ),
                                })
                            }
                            className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                        />
                        <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                            Total posts: {config.users * config.posts_per_user}
                        </p>
                    </div>

                    {/* Comments per Post */}
                    <div>
                        <label className="flex items-center text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                            <MessageCircle className="w-4 h-4 mr-2" />
                            Comments per Post
                        </label>
                        <input
                            type="number"
                            min="0"
                            max="10"
                            value={config.comments_per_post}
                            onChange={(e) =>
                                setConfig({
                                    ...config,
                                    comments_per_post: clamp(
                                        toIntOr(
                                            e.target.value,
                                            config.comments_per_post
                                        ),
                                        0,
                                        20
                                    ),
                                })
                            }
                            className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                        />
                        <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                            Total comments:{" "}
                            {config.users *
                                config.posts_per_user *
                                config.comments_per_post}
                        </p>
                    </div>

                    {/* Engagement Multiplier */}
                    <div>
                        <label className="flex items-center text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                            <Database className="w-4 h-4 mr-2" />
                            Engagement Multiplier
                        </label>
                        <input
                            type="number"
                            min="1"
                            max="10"
                            step="0.5"
                            value={config.engagement_multiplier}
                            onChange={(e) =>
                                setConfig({
                                    ...config,
                                    engagement_multiplier: clamp(
                                        toFloatOr(
                                            e.target.value,
                                            config.engagement_multiplier
                                        ),
                                        0.5,
                                        10
                                    ),
                                })
                            }
                            className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                        />
                        <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                            Views, upvotes per post (average)
                        </p>
                    </div>
                </div>

                {/* Summary */}
                <div className="mt-6 p-4 bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg">
                    <h3 className="text-sm font-semibold text-blue-900 dark:text-blue-300 mb-2">
                        Seeding Summary
                    </h3>
                    <ul className="text-sm text-blue-800 dark:text-blue-400 space-y-1">
                        <li>• {config.users} users will be created</li>
                        <li>
                            • {config.users * config.posts_per_user} posts will
                            be generated
                        </li>
                        <li>
                            •{" "}
                            {config.users *
                                config.posts_per_user *
                                config.comments_per_post}{" "}
                            comments will be added
                        </li>
                        <li>
                            • Engagement events (views, upvotes, etc.) will be
                            simulated
                        </li>
                        <li>
                            • Data will be written to S3 raw bucket for pipeline
                            ingestion
                        </li>
                    </ul>
                </div>

                {/* Action Button */}
                <div className="mt-6">
                    <button
                        onClick={handleSeed}
                        disabled={seedMutation.isPending}
                        className="w-full px-6 py-3 bg-primary-500 text-white rounded-lg hover:bg-primary-600 disabled:bg-gray-400 disabled:cursor-not-allowed transition flex items-center justify-center space-x-2"
                    >
                        {seedMutation.isPending ? (
                            <>
                                <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></div>
                                <span>Seeding Data...</span>
                            </>
                        ) : (
                            <>
                                <Database className="w-5 h-5" />
                                <span>Generate Random Data</span>
                            </>
                        )}
                    </button>
                </div>
            </div>

            {/* Result Message */}
            {seedMutation.isSuccess && (
                <div className="bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg p-6 flex items-start space-x-3">
                    <CheckCircle className="w-6 h-6 text-green-600 dark:text-green-400 flex-shrink-0 mt-0.5" />
                    <div>
                        <h3 className="text-green-900 dark:text-green-300 font-semibold mb-1">
                            Data Seeded Successfully!
                        </h3>
                        <p className="text-green-800 dark:text-green-400 text-sm">
                            {seedMutation.data?.message ||
                                "Seed completed successfully."}
                        </p>
                        {Array.isArray(seedMutation.data?.s3_paths) &&
                            seedMutation.data.s3_paths.length > 0 && (
                                <div className="mt-3 text-xs text-green-800 dark:text-green-400">
                                    <div className="font-semibold mb-1">
                                        Output paths
                                    </div>
                                    <ul className="space-y-1">
                                        {seedMutation.data.s3_paths
                                            .slice(0, 6)
                                            .map((p: string) => (
                                                <li
                                                    key={p}
                                                    className="break-all"
                                                >
                                                    {p}
                                                </li>
                                            ))}
                                    </ul>
                                </div>
                            )}
                        <div className="mt-3">
                            <a
                                href="/pipelines"
                                className="text-sm text-green-700 dark:text-green-300 underline hover:text-green-800"
                            >
                                Go to Pipeline Control →
                            </a>
                        </div>
                    </div>
                </div>
            )}

            {seedMutation.isError && (
                <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-6 flex items-start space-x-3">
                    <AlertCircle className="w-6 h-6 text-red-600 dark:text-red-400 flex-shrink-0 mt-0.5" />
                    <div>
                        <h3 className="text-red-900 dark:text-red-300 font-semibold mb-1">
                            Seeding Failed
                        </h3>
                        <p className="text-red-800 dark:text-red-400 text-sm">
                            {formatApiError(seedMutation.error)}
                        </p>
                    </div>
                </div>
            )}

            {/* Info Box */}
            <div className="bg-gray-50 dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg p-6">
                <h3 className="text-sm font-semibold text-gray-900 dark:text-white mb-3">
                    How Data Seeding Works
                </h3>
                <ol className="text-sm text-gray-700 dark:text-gray-300 space-y-2 list-decimal list-inside">
                    <li>
                        Generates random users across all 58 Algerian wilayas
                    </li>
                    <li>
                        Creates posts with realistic titles, content, and topics
                    </li>
                    <li>Adds comments from other random users</li>
                    <li>
                        Simulates engagement events (views, upvotes, downvotes)
                    </li>
                    <li>
                        Writes data as JSONL files to storage (S3 when
                        configured, otherwise local)
                    </li>
                    <li>Data becomes available for pipeline processing</li>
                </ol>
                <p className="text-xs text-gray-500 dark:text-gray-400 mt-4">
                    Note: Each click generates NEW random data. Use this to test
                    scalability and pipeline performance.
                </p>
            </div>
        </div>
    );
}
