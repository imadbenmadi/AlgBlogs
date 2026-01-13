"use client";

import Link from "next/link";
import { useMemo } from "react";

export function HeroSection() {
    const isAuthed = useMemo(() => {
        if (typeof window === "undefined") return false;
        return Boolean(localStorage.getItem("auth_token"));
    }, []);

    // Logged-in users shouldn't see the marketing hero.
    if (isAuthed) return null;

    return (
        <div className="bg-gradient-to-br from-primary-50 via-white to-secondary-50 dark:from-gray-900 dark:via-gray-800 dark:to-gray-900">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
                <div className="text-center">
                    <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold text-gray-900 dark:text-white mb-6 animate-fade-in">
                        Discover Algeria&apos;s
                        <span className="text-primary-500 block mt-2">
                            Stories & Trends
                        </span>
                    </h1>

                    <p className="text-xl text-gray-600 dark:text-gray-300 mb-8 max-w-3xl mx-auto animate-slide-up">
                        Search, filter by wilaya and topic, and share your voice
                        on Algeria&apos;s community platform.
                    </p>

                    <div className="flex flex-col sm:flex-row gap-4 justify-center items-center animate-slide-up">
                        <Link
                            href="/register"
                            className="px-8 py-3 bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition-all transform hover:scale-105 shadow-lg"
                        >
                            Get Started
                        </Link>
                        <Link
                            href="/explore"
                            className="px-8 py-3 bg-white dark:bg-gray-800 text-gray-900 dark:text-white border-2 border-gray-200 dark:border-gray-700 rounded-lg hover:border-primary-500 dark:hover:border-primary-500 transition-all"
                        >
                            Explore Topics
                        </Link>
                    </div>

                    <p className="mt-5 text-sm text-gray-600 dark:text-gray-300">
                        For a better experience, please register (upvotes,
                        comments, and saving your preferences).
                    </p>
                </div>
            </div>
        </div>
    );
}
