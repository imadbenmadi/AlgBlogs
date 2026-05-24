'use client';

import Link from 'next/link';
import { Github, Twitter, Linkedin } from 'lucide-react';

export function Footer() {
    return (
        <footer className="bg-white dark:bg-gray-800 border-t border-gray-200 dark:border-gray-700">
            <div className="container-app py-12">
                <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
                    {/* Brand */}
                    <div className="col-span-1">
                        <div className="flex items-center space-x-2 mb-4">
                            <div className="w-8 h-8 bg-primary-500 rounded-lg flex items-center justify-center">
                                <span className="text-white font-bold text-xl">A</span>
                            </div>
                            <span className="text-xl font-bold text-gray-900 dark:text-white">
                                AlgBlogs
                            </span>
                        </div>
                        <p className="text-gray-600 dark:text-gray-400 text-sm">
                            Algeria&apos;s premier community blogging platform. Connect, share, and
                            discover trending stories from all 58 wilayas.
                        </p>
                    </div>

                    {/* Quick Links */}
                    <div>
                        <h3 className="font-semibold text-gray-900 dark:text-white mb-4">
                            Quick Links
                        </h3>
                        <ul className="space-y-2">
                            <li>
                                <Link
                                    href="/"
                                    className="text-gray-600 dark:text-gray-400 hover:text-primary-500 text-sm"
                                >
                                    Home
                                </Link>
                            </li>
                            <li>
                                <Link
                                    href="/trending"
                                    className="text-gray-600 dark:text-gray-400 hover:text-primary-500 text-sm"
                                >
                                    Trending
                                </Link>
                            </li>
                            <li>
                                <Link
                                    href="/explore"
                                    className="text-gray-600 dark:text-gray-400 hover:text-primary-500 text-sm"
                                >
                                    Explore
                                </Link>
                            </li>
                        </ul>
                    </div>

                    {/* Resources */}
                    <div>
                        <h3 className="font-semibold text-gray-900 dark:text-white mb-4">
                            Resources
                        </h3>
                        <ul className="space-y-2">
                            <li>
                                <Link
                                    href="/about"
                                    className="text-gray-600 dark:text-gray-400 hover:text-primary-500 text-sm"
                                >
                                    About Us
                                </Link>
                            </li>
                            <li>
                                <Link
                                    href="/guidelines"
                                    className="text-gray-600 dark:text-gray-400 hover:text-primary-500 text-sm"
                                >
                                    Community Guidelines
                                </Link>
                            </li>
                            <li>
                                <Link
                                    href="/privacy"
                                    className="text-gray-600 dark:text-gray-400 hover:text-primary-500 text-sm"
                                >
                                    Privacy Policy
                                </Link>
                            </li>
                        </ul>
                    </div>

                    {/* Contact */}
                    <div>
                        <h3 className="font-semibold text-gray-900 dark:text-white mb-4">
                            Connect
                        </h3>
                        <div className="flex space-x-4">
                            <a
                                href="#"
                                aria-label="Twitter"
                                className="text-gray-600 dark:text-gray-400 hover:text-primary-500"
                            >
                                <Twitter className="w-5 h-5" />
                            </a>
                            <a
                                href="#"
                                aria-label="GitHub"
                                className="text-gray-600 dark:text-gray-400 hover:text-primary-500"
                            >
                                <Github className="w-5 h-5" />
                            </a>
                            <a
                                href="#"
                                aria-label="LinkedIn"
                                className="text-gray-600 dark:text-gray-400 hover:text-primary-500"
                            >
                                <Linkedin className="w-5 h-5" />
                            </a>
                        </div>
                    </div>
                </div>

                <div className="mt-8 pt-8 border-t border-gray-200 dark:border-gray-700">
                    <p className="text-center text-gray-600 dark:text-gray-400 text-sm">
                        © {new Date().getFullYear()} AlgBlogs. All rights reserved.
                    </p>
                </div>
            </div>
        </footer>
    );
}
