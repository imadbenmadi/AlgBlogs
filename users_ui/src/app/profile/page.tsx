"use client";

import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { authApi } from "@/lib/api";
import { WILAYAS } from "@/types";
import { useRouter } from "next/navigation";

export default function ProfilePage() {
    const router = useRouter();
    const [hasToken, setHasToken] = useState(false);

    useEffect(() => {
        const token = localStorage.getItem("auth_token");
        setHasToken(!!token);
        if (!token) router.push("/login?next=/profile");
    }, [router]);

    const {
        data: me,
        isLoading,
        error,
    } = useQuery({
        queryKey: ["me"],
        queryFn: () => authApi.me(),
        enabled: hasToken,
        retry: false,
    });

    if (!hasToken) {
        return null;
    }

    return (
        <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
            <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
                <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                    <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
                        Profile
                    </h1>

                    {isLoading ? (
                        <p className="mt-4 text-gray-600 dark:text-gray-400">
                            Loading...
                        </p>
                    ) : error ? (
                        <p className="mt-4 text-red-600">
                            Failed to load profile.
                        </p>
                    ) : me ? (
                        <div className="mt-6 space-y-2 text-gray-800 dark:text-gray-200">
                            <div>
                                <span className="font-medium">Username:</span>{" "}
                                {me.username}
                            </div>
                            {me.email ? (
                                <div>
                                    <span className="font-medium">Email:</span>{" "}
                                    {me.email}
                                </div>
                            ) : null}
                            {me.phone ? (
                                <div>
                                    <span className="font-medium">Phone:</span>{" "}
                                    {me.phone}
                                </div>
                            ) : null}
                            <div>
                                <span className="font-medium">Wilaya:</span>{" "}
                                {me.wilaya_id}. {WILAYAS[me.wilaya_id]}
                            </div>
                            <div>
                                <span className="font-medium">Created:</span>{" "}
                                {new Date(me.created_at).toLocaleString()}
                            </div>
                        </div>
                    ) : null}
                </div>
            </div>
        </div>
    );
}
