"use client";

import { useMemo, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { adminApi } from "@/lib/api";

const schema = z.object({
    email: z
        .string()
        .email("Enter a valid email")
        .transform((v) => v.trim()),
    password: z.string().min(4, "Password is required"),
});

type FormValues = z.infer<typeof schema>;

function getErrorMessage(error: unknown): string {
    if (typeof error === "string") return error;
    if (error && typeof error === "object") {
        const anyErr = error as any;
        const detail = anyErr?.response?.data?.detail;
        if (typeof detail === "string") return detail;
        const msg = anyErr?.message;
        if (typeof msg === "string") return msg;
    }
    return "Login failed";
}

export default function AdminLoginClient() {
    const router = useRouter();
    const searchParams = useSearchParams();
    const nextUrl = useMemo(
        () => searchParams.get("next") || "/",
        [searchParams]
    );
    const [submitError, setSubmitError] = useState<string | null>(null);

    const {
        register,
        handleSubmit,
        formState: { errors, isSubmitting },
    } = useForm<FormValues>({
        resolver: zodResolver(schema),
        defaultValues: {
            email: "admin@algblogs.local",
            password: "",
        },
    });

    const onSubmit = async (values: FormValues) => {
        setSubmitError(null);
        try {
            const res = await adminApi.post<{ token: string }>(
                "/admin/auth/login",
                values
            );
            localStorage.setItem("admin_token", res.data.token);
            window.dispatchEvent(new Event("admin_token_changed"));
            router.push(nextUrl);
        } catch (err) {
            setSubmitError(getErrorMessage(err));
        }
    };

    return (
        <div className="min-h-screen bg-gray-50 dark:bg-gray-900 flex items-center justify-center px-4 py-12">
            <div className="w-full max-w-md bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
                    Admin sign in
                </h1>
                <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
                    Sign in to manage pipelines, seeding, and moderation.
                </p>

                {submitError && (
                    <div className="mt-4 rounded-lg border border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-900/20 p-3 text-sm text-red-700 dark:text-red-300">
                        {submitError}
                    </div>
                )}

                <form
                    onSubmit={handleSubmit(onSubmit)}
                    className="mt-6 space-y-4"
                >
                    <div>
                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                            Admin email
                        </label>
                        <input
                            type="email"
                            autoComplete="email"
                            {...register("email")}
                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-primary-500"
                        />
                        {errors.email && (
                            <p className="mt-1 text-sm text-red-600">
                                {errors.email.message}
                            </p>
                        )}
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                            Password
                        </label>
                        <input
                            type="password"
                            autoComplete="current-password"
                            {...register("password")}
                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-primary-500"
                        />
                        {errors.password && (
                            <p className="mt-1 text-sm text-red-600">
                                {errors.password.message}
                            </p>
                        )}
                    </div>

                    <button
                        type="submit"
                        disabled={isSubmitting}
                        className="w-full rounded-lg bg-primary-500 px-4 py-2 text-white font-medium hover:bg-primary-600 transition disabled:opacity-60"
                    >
                        {isSubmitting ? "Signing in..." : "Sign in"}
                    </button>
                </form>

                <p className="mt-6 text-xs text-gray-500 dark:text-gray-400">
                    Default credentials are configured via API env vars
                    `ADMIN_EMAIL` and `ADMIN_PASSWORD`.
                </p>
            </div>
        </div>
    );
}
