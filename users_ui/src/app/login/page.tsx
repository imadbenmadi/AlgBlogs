import { Suspense } from "react";
import LoginClient from "./LoginClient";

export default function LoginPage() {
    return (
        <Suspense
            fallback={
                <div className="min-h-screen bg-gray-50 dark:bg-gray-900 flex items-center justify-center px-4 py-12">
                    <div className="w-full max-w-md bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                        <div className="h-6 w-28 bg-gray-200 dark:bg-gray-700 rounded" />
                        <div className="mt-3 h-4 w-64 bg-gray-200 dark:bg-gray-700 rounded" />
                        <div className="mt-8 h-10 w-full bg-gray-200 dark:bg-gray-700 rounded" />
                        <div className="mt-4 h-10 w-full bg-gray-200 dark:bg-gray-700 rounded" />
                        <div className="mt-6 h-10 w-full bg-gray-200 dark:bg-gray-700 rounded" />
                    </div>
                </div>
            }
        >
            <LoginClient />
        </Suspense>
    );
}
