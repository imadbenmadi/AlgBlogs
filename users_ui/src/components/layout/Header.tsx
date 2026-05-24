'use client';

import Link from 'next/link';
import { useState, useEffect } from 'react';
import { Menu, X, Search, User, LogOut } from 'lucide-react';
import { usePathname, useRouter } from 'next/navigation';

export function Header() {
    const [isMenuOpen, setIsMenuOpen] = useState(false);
    const [isLoggedIn, setIsLoggedIn] = useState(false);
    const router = useRouter();
    const pathname = usePathname();

    const closeMenu = () => setIsMenuOpen(false);

    useEffect(() => {
        const syncAuth = () => {
            const token = localStorage.getItem('auth_token');
            setIsLoggedIn(!!token);
        };

        syncAuth();

        window.addEventListener('storage', syncAuth);
        window.addEventListener('auth_token_changed', syncAuth as EventListener);
        return () => {
            window.removeEventListener('storage', syncAuth);
            window.removeEventListener('auth_token_changed', syncAuth as EventListener);
        };
    }, [pathname]);

    const handleLogout = () => {
        localStorage.removeItem('auth_token');
        window.dispatchEvent(new Event('auth_token_changed'));
        router.push('/');
    };

    return (
        <header className="sticky top-0 z-50 border-b border-gray-200/70 dark:border-gray-700/70 bg-white/80 dark:bg-gray-800/80 backdrop-blur">
            <nav className="container-app">
                <div className="flex justify-between items-center h-16">
                    {/* Logo */}
                    <Link
                        href="/"
                        className="flex items-center space-x-2"
                        onClick={closeMenu}
                    >
                        <div className="w-8 h-8 bg-primary-500 rounded-lg flex items-center justify-center">
                            <span className="text-white font-bold text-xl">A</span>
                        </div>
                        <span className="text-xl font-bold text-gray-900 dark:text-white">
                            AlgBlogs
                        </span>
                    </Link>

                    {/* Desktop Navigation */}
                    <div className="hidden md:flex items-center space-x-8">
                        <Link
                            href="/"
                            className="text-sm font-medium text-gray-700 dark:text-gray-300 hover:text-primary-500 transition"
                        >
                            Feed
                        </Link>
                        {isLoggedIn ? (
                            <>
                                <Link
                                    href="/posts/new"
                                    className="text-sm font-medium text-gray-700 dark:text-gray-300 hover:text-primary-500 transition"
                                >
                                    New Post
                                </Link>
                                <Link
                                    href="/saved"
                                    className="text-sm font-medium text-gray-700 dark:text-gray-300 hover:text-primary-500 transition"
                                >
                                    Saved
                                </Link>
                            </>
                        ) : null}
                        <Link
                            href="/trending"
                            className="text-sm font-medium text-gray-700 dark:text-gray-300 hover:text-primary-500 transition"
                        >
                            Trending
                        </Link>
                        <Link
                            href="/explore"
                            className="text-sm font-medium text-gray-700 dark:text-gray-300 hover:text-primary-500 transition"
                        >
                            Explore
                        </Link>
                    </div>

                    {/* Search & Auth */}
                    <div className="hidden md:flex items-center space-x-4">
                        <button
                            type="button"
                            aria-label="Search"
                            className="p-2 text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition"
                        >
                            <Search className="w-5 h-5" />
                        </button>

                        {isLoggedIn ? (
                            <div className="flex items-center space-x-2">
                                <Link
                                    href="/profile"
                                    aria-label="Profile"
                                    className="p-2 text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition"
                                >
                                    <User className="w-5 h-5" />
                                </Link>
                                <button
                                    onClick={handleLogout}
                                    aria-label="Sign out"
                                    className="p-2 text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition"
                                >
                                    <LogOut className="w-5 h-5" />
                                </button>
                            </div>
                        ) : (
                            <div className="flex items-center space-x-2">
                                <Link
                                    href="/login"
                                    className="btn btn-outline"
                                >
                                    Sign In
                                </Link>
                                <Link
                                    href="/register"
                                    className="btn btn-primary"
                                >
                                    Sign Up
                                </Link>
                            </div>
                        )}
                    </div>

                    {/* Mobile menu button */}
                    <button
                        onClick={() => setIsMenuOpen(!isMenuOpen)}
                        type="button"
                        aria-label={isMenuOpen ? 'Close menu' : 'Open menu'}
                        className="md:hidden p-2 rounded-lg text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700"
                    >
                        {isMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
                    </button>
                </div>

                {/* Mobile menu */}
                {isMenuOpen && (
                    <div className="md:hidden py-4 space-y-2">
                        <Link
                            href="/"
                            onClick={closeMenu}
                            className="block px-4 py-2 text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg"
                        >
                            Feed
                        </Link>
                        {isLoggedIn ? (
                            <>
                                <Link
                                    href="/posts/new"
                                    onClick={closeMenu}
                                    className="block px-4 py-2 text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg"
                                >
                                    New Post
                                </Link>
                                <Link
                                    href="/saved"
                                    onClick={closeMenu}
                                    className="block px-4 py-2 text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg"
                                >
                                    Saved
                                </Link>
                            </>
                        ) : null}
                        <Link
                            href="/trending"
                            onClick={closeMenu}
                            className="block px-4 py-2 text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg"
                        >
                            Trending
                        </Link>
                        <Link
                            href="/explore"
                            onClick={closeMenu}
                            className="block px-4 py-2 text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg"
                        >
                            Explore
                        </Link>
                        {isLoggedIn ? (
                            <>
                                <Link
                                    href="/profile"
                                    onClick={closeMenu}
                                    className="block px-4 py-2 text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg"
                                >
                                    Profile
                                </Link>
                                <button
                                    onClick={handleLogout}
                                    className="block w-full text-left px-4 py-2 text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg"
                                >
                                    Sign Out
                                </button>
                            </>
                        ) : (
                            <>
                                <Link
                                    href="/login"
                                    onClick={closeMenu}
                                    className="block px-4 py-2 text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg"
                                >
                                    Sign In
                                </Link>
                                <Link
                                    href="/register"
                                    onClick={closeMenu}
                                    className="block px-4 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600"
                                >
                                    Sign Up
                                </Link>
                            </>
                        )}
                    </div>
                )}
            </nav>
        </header>
    );
}
