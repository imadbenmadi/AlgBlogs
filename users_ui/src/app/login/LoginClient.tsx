"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useMemo, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { authApi } from "@/lib/api";

const schema = z.object({
    identifier: z
        .string()
        .min(3, "Enter your email or phone")
        .transform((v) => v.trim())
        .refine(
            (v) => {
                if (v.includes("@")) {
                    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v);
                }
                return /^\+?[0-9]{8,15}$/.test(v);
            },
            { message: "Enter a valid email or phone" }
        ),
    password: z.string().min(6, "Password must be at least 6 characters"),
});

type FormValues = z.infer<typeof schema>;

function getErrorMessage(error: unknown): string {
    if (typeof error === "string") return error;
    if (error && typeof error === "object") {
        const anyErr = error as any;
        const detail = anyErr?.response?.data?.detail;
        if (typeof detail === "string") return detail;
        if (Array.isArray(detail) && detail.length > 0) {
            const msg = detail[0]?.msg;
            if (typeof msg === "string") return msg;
        }
        const msg = anyErr?.message;
        if (typeof msg === "string") return msg;
    }
    return "Login failed. Please try again.";
}

export default function LoginClient() {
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
            identifier: "",
            password: "",
        },
    });

    const onSubmit = async (values: FormValues) => {
        setSubmitError(null);
        try {
            const { token } = await authApi.login(values);
            localStorage.setItem("auth_token", token);
            window.dispatchEvent(new Event("auth_token_changed"));
            router.push(nextUrl);
        } catch (err) {
            setSubmitError(getErrorMessage(err));
        }
    };

    return (
        <div className="min-h-screen bg-gray-50 dark:bg-gray-900 flex items-center justify-center px-4 py-12">
            <div className="w-full max-w-md bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
                    Sign in
                </h1>
                <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
                    Welcome back. Enter your credentials to continue.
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
                            Email or phone
                        </label>
                        <input
                            type="text"
                            autoComplete="username"
                            {...register("identifier")}
                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-primary-500"
                        />
                        {errors.identifier && (
                            <p className="mt-1 text-sm text-red-600">
                                {errors.identifier.message}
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

                <p className="mt-6 text-sm text-gray-600 dark:text-gray-400">
                    New here?{" "}
                    <Link
                        href="/register"
                        className="text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Create an account
                    </Link>
                </p>
            </div>
        </div>
    );
}
