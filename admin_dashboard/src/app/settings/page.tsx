"use client";

import { useRouter } from "next/navigation";

export default function SettingsPage() {
    const router = useRouter();

    const logout = () => {
        localStorage.removeItem("admin_token");
        window.dispatchEvent(new Event("admin_token_changed"));
        router.push("/login");
    };

    return (
        <div className="p-8 space-y-6">
            <div>
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                    Settings
                </h1>
                <p className="text-gray-600 dark:text-gray-400 mt-2">
                    Environment-based configuration and admin session.
                </p>
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6 space-y-3">
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                    Admin credentials
                </h2>
                <p className="text-sm text-gray-700 dark:text-gray-300">
                    API reads admin credentials from `ADMIN_EMAIL` and
                    `ADMIN_PASSWORD`.
                </p>
                <p className="text-sm text-gray-700 dark:text-gray-300">
                    If you didn’t set them, the default is
                    `admin@algblogs.local` / `admin1234`.
                </p>
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6 space-y-3">
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                    S3 / local seeding
                </h2>
                <p className="text-sm text-gray-700 dark:text-gray-300">
                    If AWS keys aren’t configured, the API now writes seed
                    output locally under `local_seed/` in the repo.
                </p>
                <p className="text-sm text-gray-700 dark:text-gray-300">
                    To enable S3: set `AWS_ACCESS_KEY_ID`,
                    `AWS_SECRET_ACCESS_KEY`, and optional `AWS_REGION`, then
                    restart the API.
                </p>
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <button
                    onClick={logout}
                    className="px-4 py-2 rounded-lg bg-gray-900 text-white dark:bg-white dark:text-gray-900"
                >
                    Sign out
                </button>
            </div>
        </div>
    );
}
