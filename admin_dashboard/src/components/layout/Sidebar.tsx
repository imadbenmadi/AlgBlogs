"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
    LayoutDashboard,
    Database,
    TrendingUp,
    List,
    HeartPulse,
    BarChart3,
    Activity,
    Calendar,
    Users,
    FileText,
    Shield,
    Settings,
    Star,
    LogOut,
} from "lucide-react";

const navigation = [
    { name: "Dashboard", href: "/", icon: LayoutDashboard },
    { name: "Analytics", href: "/analytics", icon: BarChart3 },
    { name: "Data Seeding", href: "/seed", icon: Database },
    { name: "Users", href: "/users", icon: Users },
    { name: "Posts", href: "/posts", icon: FileText },
    { name: "Feed Preview", href: "/feed-preview", icon: List },
    { name: "Pipeline Control", href: "/pipelines", icon: Activity },
    { name: "Data Quality", href: "/dq", icon: Activity },
    { name: "Manual Events", href: "/events", icon: Calendar },
    { name: "Featured Posts", href: "/featured", icon: Star },
    { name: "Trends Analytics", href: "/trends", icon: TrendingUp },
    { name: "Emotion Analytics", href: "/emotion", icon: HeartPulse },
    { name: "Community Health", href: "/community-health", icon: BarChart3 },
    { name: "Moderation", href: "/moderation", icon: Shield },
    { name: "Automod", href: "/automod", icon: Shield },
    { name: "Reports", href: "/reports", icon: FileText },
    { name: "Settings", href: "/settings", icon: Settings },
];

export function Sidebar() {
    const pathname = usePathname();

    const logout = () => {
        localStorage.removeItem("admin_token");
        window.dispatchEvent(new Event("admin_token_changed"));
        window.location.href = "/login";
    };

    return (
        <div className="w-64 bg-white dark:bg-gray-800 border-r border-gray-200 dark:border-gray-700">
            <div className="flex flex-col h-full">
                {/* Logo */}
                <div className="p-6 border-b border-gray-200 dark:border-gray-700">
                    <div className="flex items-center space-x-3">
                        <div className="w-10 h-10 bg-primary-500 rounded-lg flex items-center justify-center">
                            <span className="text-white font-bold text-xl">
                                A
                            </span>
                        </div>
                        <div>
                            <h1 className="text-lg font-bold text-gray-900 dark:text-white">
                                AlgBlogs
                            </h1>
                            <p className="text-xs text-gray-500 dark:text-gray-400">
                                Admin Dashboard
                            </p>
                        </div>
                    </div>
                </div>

                {/* Navigation */}
                <nav className="flex-1 p-4 space-y-1">
                    {navigation.map((item) => {
                        const isActive = pathname === item.href;
                        const Icon = item.icon;

                        return (
                            <Link
                                key={item.name}
                                href={item.href}
                                className={`
                  flex items-center space-x-3 px-4 py-3 rounded-lg transition-colors
                  ${
                      isActive
                          ? "bg-primary-50 dark:bg-primary-900/20 text-primary-600 dark:text-primary-400"
                          : "text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700"
                  }
                `}
                            >
                                <Icon className="w-5 h-5" />
                                <span className="font-medium">{item.name}</span>
                            </Link>
                        );
                    })}
                </nav>

                {/* Footer */}
                <div className="p-4 border-t border-gray-200 dark:border-gray-700">
                    <button
                        onClick={logout}
                        className="w-full mb-3 flex items-center justify-center space-x-2 px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700"
                    >
                        <LogOut className="w-4 h-4" />
                        <span className="text-sm font-medium">Sign out</span>
                    </button>
                    <p className="text-xs text-gray-500 dark:text-gray-400 text-center">
                        AlgBlogs Intelligence Platform v1.0
                    </p>
                </div>
            </div>
        </div>
    );
}
