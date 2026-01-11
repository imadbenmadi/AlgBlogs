"use client";

import Link from "next/link";
import { TrendingUp, Users, MapPin } from "lucide-react";

export function HeroSection() {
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
                        Connect with your wilaya, explore trending topics, and
                        share your voice on Algeria&apos;s premier community
                        platform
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

                    {/* Stats */}
                    <div className="mt-16 grid grid-cols-1 md:grid-cols-3 gap-8">
                        <div className="flex flex-col items-center">
                            <div className="w-12 h-12 bg-primary-100 dark:bg-primary-900 rounded-lg flex items-center justify-center mb-3">
                                <TrendingUp className="w-6 h-6 text-primary-500" />
                            </div>
                            <h3 className="text-2xl font-bold text-gray-900 dark:text-white">
                                1000+
                            </h3>
                            <p className="text-gray-600 dark:text-gray-400">
                                Trending Topics
                            </p>
                        </div>

                        <div className="flex flex-col items-center">
                            <div className="w-12 h-12 bg-secondary-100 dark:bg-secondary-900 rounded-lg flex items-center justify-center mb-3">
                                <Users className="w-6 h-6 text-secondary-500" />
                            </div>
                            <h3 className="text-2xl font-bold text-gray-900 dark:text-white">
                                5000+
                            </h3>
                            <p className="text-gray-600 dark:text-gray-400">
                                Active Users
                            </p>
                        </div>

                        <div className="flex flex-col items-center">
                            <div className="w-12 h-12 bg-green-100 dark:bg-green-900 rounded-lg flex items-center justify-center mb-3">
                                <MapPin className="w-6 h-6 text-green-500" />
                            </div>
                            <h3 className="text-2xl font-bold text-gray-900 dark:text-white">
                                58
                            </h3>
                            <p className="text-gray-600 dark:text-gray-400">
                                Wilayas Connected
                            </p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
