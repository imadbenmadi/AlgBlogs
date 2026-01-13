"use client";

import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { authApi } from "@/lib/api";
import { WILAYAS } from "@/types";
import { useRouter } from "next/navigation";
import Link from "next/link";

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
    return "Request failed.";
}

export default function ProfilePage() {
    const router = useRouter();
    const queryClient = useQueryClient();
    const [hasToken, setHasToken] = useState(false);
    const [saveMessage, setSaveMessage] = useState<string | null>(null);
    const [passwordMessage, setPasswordMessage] = useState<string | null>(null);

    const wilayaOptions = useMemo(
        () =>
            Object.entries(WILAYAS)
                .map(([id, name]) => ({ id: Number(id), name }))
                .filter((w) => Number.isFinite(w.id) && !!w.name)
                .sort((a, b) => a.id - b.id),
        []
    );

    const [username, setUsername] = useState("");
    const [email, setEmail] = useState("");
    const [phone, setPhone] = useState("");
    const [wilayaId, setWilayaId] = useState<number>(1);
    const [birthYear, setBirthYear] = useState<string>("");
    const [showSensitiveContent, setShowSensitiveContent] =
        useState<boolean>(false);

    const [currentPassword, setCurrentPassword] = useState("");
    const [newPassword, setNewPassword] = useState("");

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

    useEffect(() => {
        if (!me) return;
        setUsername(me.username || "");
        setEmail(me.email || "");
        setPhone(me.phone || "");
        setWilayaId(me.wilaya_id || 1);
        setBirthYear(
            typeof me.birth_year === "number" && Number.isFinite(me.birth_year)
                ? String(me.birth_year)
                : ""
        );
        setShowSensitiveContent(!!me.show_sensitive_content);
    }, [me]);

    const updateMeMutation = useMutation({
        mutationFn: async () => {
            const trimmed = birthYear.trim();
            let parsedBirthYear: number | null = null;
            if (trimmed) {
                const n = Number(trimmed);
                const currentYear = new Date().getFullYear();
                if (!Number.isFinite(n) || !Number.isInteger(n)) {
                    throw new Error("Birth year must be a valid year.");
                }
                if (n < 1900 || n > currentYear) {
                    throw new Error(
                        `Birth year must be between 1900 and ${currentYear}.`
                    );
                }
                parsedBirthYear = n;
            }

            return authApi.updateMe({
                username: username.trim() || null,
                email: email.trim() || null,
                phone: phone.trim() || null,
                wilaya_id: wilayaId || null,
                birth_year: parsedBirthYear,
                show_sensitive_content: showSensitiveContent,
            });
        },
        onSuccess: async () => {
            setSaveMessage("Profile updated.");
            await queryClient.invalidateQueries({ queryKey: ["me"] });
            await queryClient.invalidateQueries({ queryKey: ["feed"] });
        },
        onError: (err) => {
            if (err instanceof Error && err.message) {
                setSaveMessage(err.message);
                return;
            }
            setSaveMessage(getErrorMessage(err));
        },
    });

    const changePasswordMutation = useMutation({
        mutationFn: async () =>
            authApi.changePassword({
                current_password: currentPassword,
                new_password: newPassword,
            }),
        onSuccess: () => {
            setPasswordMessage("Password changed.");
            setCurrentPassword("");
            setNewPassword("");
        },
        onError: (err) => {
            setPasswordMessage(getErrorMessage(err));
        },
    });

    if (!hasToken) {
        return null;
    }

    return (
        <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
            <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
                <div className="flex items-center justify-between gap-4">
                    <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
                        Profile
                    </h1>
                    <Link
                        href="/profile/posts"
                        className="text-primary-500 hover:text-primary-600 font-medium"
                    >
                        My Posts
                    </Link>
                </div>

                <div className="mt-6 grid grid-cols-1 gap-6">
                    <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                        <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                            Account Details
                        </h2>

                        {isLoading ? (
                            <p className="mt-4 text-gray-600 dark:text-gray-400">
                                Loading...
                            </p>
                        ) : error ? (
                            <p className="mt-4 text-red-600">
                                Failed to load profile.
                            </p>
                        ) : me ? (
                            <>
                                <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-4">
                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                            Username
                                        </label>
                                        <input
                                            value={username}
                                            onChange={(e) =>
                                                setUsername(e.target.value)
                                            }
                                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-gray-900 dark:text-white"
                                        />
                                    </div>

                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                            Wilaya
                                        </label>
                                        <select
                                            value={wilayaId}
                                            onChange={(e) =>
                                                setWilayaId(
                                                    Number(e.target.value)
                                                )
                                            }
                                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-gray-900 dark:text-white"
                                        >
                                            {wilayaOptions.map((w) => (
                                                <option key={w.id} value={w.id}>
                                                    {w.id}. {w.name}
                                                </option>
                                            ))}
                                        </select>
                                    </div>

                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                            Email
                                        </label>
                                        <input
                                            value={email}
                                            onChange={(e) =>
                                                setEmail(e.target.value)
                                            }
                                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-gray-900 dark:text-white"
                                            placeholder="optional"
                                        />
                                    </div>

                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                            Phone
                                        </label>
                                        <input
                                            value={phone}
                                            onChange={(e) =>
                                                setPhone(e.target.value)
                                            }
                                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-gray-900 dark:text-white"
                                            placeholder="optional"
                                        />
                                    </div>

                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                            Birth year
                                        </label>
                                        <input
                                            value={birthYear}
                                            onChange={(e) =>
                                                setBirthYear(e.target.value)
                                            }
                                            inputMode="numeric"
                                            placeholder="e.g. 2000"
                                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-gray-900 dark:text-white"
                                        />
                                        <p className="mt-1 text-xs text-gray-500 dark:text-gray-400">
                                            Used for 18+ sensitive content
                                            policy.
                                        </p>
                                    </div>

                                    <div className="sm:col-span-2">
                                        <label className="flex items-start gap-3">
                                            <input
                                                type="checkbox"
                                                checked={showSensitiveContent}
                                                onChange={(e) =>
                                                    setShowSensitiveContent(
                                                        e.target.checked
                                                    )
                                                }
                                                className="mt-1 h-4 w-4 rounded border-gray-300 dark:border-gray-600"
                                            />
                                            <span className="text-sm text-gray-800 dark:text-gray-200">
                                                I’m 18+ and I want to see
                                                sensitive/exclusive content
                                            </span>
                                        </label>
                                        <p className="mt-1 text-xs text-gray-500 dark:text-gray-400">
                                            If you’re under 18, sensitive
                                            content is hidden regardless of this
                                            setting.
                                        </p>
                                    </div>
                                </div>

                                <div className="mt-4 flex items-center justify-between gap-4">
                                    <div className="text-sm text-gray-600 dark:text-gray-400">
                                        Created:{" "}
                                        {new Date(
                                            me.created_at
                                        ).toLocaleString()}
                                    </div>
                                    <button
                                        onClick={() => {
                                            setSaveMessage(null);
                                            updateMeMutation.mutate();
                                        }}
                                        disabled={updateMeMutation.isPending}
                                        className="rounded-lg bg-primary-500 px-4 py-2 text-white font-medium hover:bg-primary-600 transition disabled:opacity-60"
                                    >
                                        {updateMeMutation.isPending
                                            ? "Saving..."
                                            : "Save Changes"}
                                    </button>
                                </div>

                                {saveMessage ? (
                                    <div className="mt-3 rounded-lg border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900/30 p-3 text-sm text-gray-800 dark:text-gray-200">
                                        {saveMessage}
                                    </div>
                                ) : null}
                            </>
                        ) : null}
                    </div>

                    <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                        <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                            Change Password
                        </h2>
                        <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-4">
                            <div>
                                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                    Current password
                                </label>
                                <input
                                    type="password"
                                    value={currentPassword}
                                    onChange={(e) =>
                                        setCurrentPassword(e.target.value)
                                    }
                                    className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-gray-900 dark:text-white"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                    New password
                                </label>
                                <input
                                    type="password"
                                    value={newPassword}
                                    onChange={(e) =>
                                        setNewPassword(e.target.value)
                                    }
                                    className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-gray-900 dark:text-white"
                                />
                            </div>
                        </div>

                        <div className="mt-4 flex justify-end">
                            <button
                                onClick={() => {
                                    setPasswordMessage(null);
                                    changePasswordMutation.mutate();
                                }}
                                disabled={
                                    changePasswordMutation.isPending ||
                                    !currentPassword ||
                                    !newPassword
                                }
                                className="rounded-lg bg-primary-500 px-4 py-2 text-white font-medium hover:bg-primary-600 transition disabled:opacity-60"
                            >
                                {changePasswordMutation.isPending
                                    ? "Updating..."
                                    : "Update Password"}
                            </button>
                        </div>

                        {passwordMessage ? (
                            <div className="mt-3 rounded-lg border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900/30 p-3 text-sm text-gray-800 dark:text-gray-200">
                                {passwordMessage}
                            </div>
                        ) : null}
                    </div>
                </div>
            </div>
        </div>
    );
}
