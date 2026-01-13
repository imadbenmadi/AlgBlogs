"use client";

import { useMemo, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";

type AdminUser = {
    id: string;
    email?: string | null;
    phone?: string | null;
    username: string;
    wilaya_id: number;
    created_at: string;
    is_banned?: boolean;
    ban_reason?: string | null;
    banned_until?: string | null;
};

export default function UsersPage() {
    const [q, setQ] = useState("");
    const [selected, setSelected] = useState<AdminUser | null>(null);
    const [form, setForm] = useState({
        email: "",
        phone: "",
        username: "",
        wilaya_id: 16,
        password: "",
    });

    const [banReason, setBanReason] = useState("");

    const usersQuery = useQuery({
        queryKey: ["admin", "users", q],
        queryFn: async () => {
            const res = await adminApi.get<AdminUser[]>("/admin/users", {
                params: { q: q.trim() || undefined, limit: 100, offset: 0 },
            });
            return res.data;
        },
        retry: false,
    });

    const updateMutation = useMutation({
        mutationFn: async () => {
            if (!selected) {
                throw new Error("No user selected");
            }
            const body: any = {
                email: form.email === "" ? null : form.email,
                phone: form.phone === "" ? null : form.phone,
                username: form.username || undefined,
                wilaya_id: form.wilaya_id || undefined,
            };
            if (form.password) body.password = form.password;
            const res = await adminApi.patch(
                `/admin/users/${selected.id}`,
                body
            );
            return res.data as AdminUser;
        },
        onSuccess: (updated) => {
            setSelected(updated);
            usersQuery.refetch();
            setForm((f) => ({ ...f, password: "" }));
        },
    });

    const banMutation = useMutation({
        mutationFn: async () => {
            if (!selected) throw new Error("No user selected");
            const res = await adminApi.post(`/admin/users/${selected.id}/ban`, {
                reason: banReason || undefined,
            });
            return res.data as AdminUser;
        },
        onSuccess: (updated) => {
            setSelected(updated);
            usersQuery.refetch();
        },
    });

    const unbanMutation = useMutation({
        mutationFn: async () => {
            if (!selected) throw new Error("No user selected");
            const res = await adminApi.post(
                `/admin/users/${selected.id}/unban`
            );
            return res.data as AdminUser;
        },
        onSuccess: (updated) => {
            setSelected(updated);
            usersQuery.refetch();
        },
    });

    const tableRows = useMemo(() => usersQuery.data || [], [usersQuery.data]);

    return (
        <div className="p-8 space-y-6">
            <div>
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                    Users
                </h1>
                <p className="text-gray-600 dark:text-gray-400 mt-2">
                    Manage registered users stored in SQLite (auth database).
                </p>
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-4">
                <div className="flex gap-3">
                    <input
                        value={q}
                        onChange={(e) => setQ(e.target.value)}
                        placeholder="Search by username/email/phone"
                        className="flex-1 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                    />
                    <button
                        onClick={() => usersQuery.refetch()}
                        className="rounded-lg bg-primary-500 px-4 py-2 text-white font-medium hover:bg-primary-600 transition"
                    >
                        Search
                    </button>
                </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-2 bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                    <div className="flex items-center justify-between">
                        <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                            Users
                        </h2>
                        <button
                            onClick={() => usersQuery.refetch()}
                            className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                        >
                            Refresh
                        </button>
                    </div>

                    {usersQuery.isLoading ? (
                        <p className="mt-4 text-gray-600 dark:text-gray-400">
                            Loading...
                        </p>
                    ) : usersQuery.isError ? (
                        <p className="mt-4 text-red-600">
                            Failed to load users.
                        </p>
                    ) : (
                        <div className="mt-4 overflow-x-auto">
                            <table className="min-w-full text-sm">
                                <thead>
                                    <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                                        <th className="py-2 pr-4">Username</th>
                                        <th className="py-2 pr-4">Email</th>
                                        <th className="py-2 pr-4">Phone</th>
                                        <th className="py-2 pr-4">Wilaya</th>
                                        <th className="py-2 pr-4">Banned</th>
                                        <th className="py-2 pr-4">Created</th>
                                    </tr>
                                </thead>
                                <tbody className="text-gray-800 dark:text-gray-200">
                                    {tableRows.map((u) => (
                                        <tr
                                            key={u.id}
                                            className={`border-b border-gray-200 dark:border-gray-700 cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-900/30 ${
                                                selected?.id === u.id
                                                    ? "bg-primary-50 dark:bg-primary-900/20"
                                                    : ""
                                            }`}
                                            onClick={() => {
                                                setSelected(u);
                                                setForm({
                                                    email: u.email || "",
                                                    phone: u.phone || "",
                                                    username: u.username || "",
                                                    wilaya_id:
                                                        u.wilaya_id || 16,
                                                    password: "",
                                                });
                                                setBanReason(
                                                    u.ban_reason || ""
                                                );
                                            }}
                                        >
                                            <td className="py-2 pr-4 font-medium">
                                                {u.username}
                                            </td>
                                            <td className="py-2 pr-4">
                                                {u.email || "—"}
                                            </td>
                                            <td className="py-2 pr-4">
                                                {u.phone || "—"}
                                            </td>
                                            <td className="py-2 pr-4">
                                                {u.wilaya_id}
                                            </td>
                                            <td className="py-2 pr-4">
                                                {u.is_banned ? (
                                                    <span className="text-red-600 dark:text-red-300 font-medium">
                                                        Yes
                                                    </span>
                                                ) : (
                                                    <span className="text-gray-500 dark:text-gray-400">
                                                        No
                                                    </span>
                                                )}
                                            </td>
                                            <td className="py-2 pr-4 whitespace-nowrap">
                                                {new Date(
                                                    u.created_at
                                                ).toLocaleString()}
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    )}
                </div>

                <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                    <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                        Edit User
                    </h2>
                    {!selected ? (
                        <p className="mt-3 text-gray-600 dark:text-gray-400">
                            Select a user to edit their profile.
                        </p>
                    ) : (
                        <div className="mt-4 space-y-3">
                            <div className="rounded-lg border border-gray-200 dark:border-gray-700 p-3">
                                <div className="flex items-center justify-between">
                                    <div>
                                        <div className="text-sm font-medium text-gray-900 dark:text-white">
                                            Moderation
                                        </div>
                                        <div className="text-xs text-gray-600 dark:text-gray-400">
                                            Status:{" "}
                                            {selected.is_banned
                                                ? "BANNED"
                                                : "Active"}
                                        </div>
                                        {selected.is_banned &&
                                        selected.ban_reason ? (
                                            <div className="mt-1 text-xs text-gray-600 dark:text-gray-400">
                                                Reason: {selected.ban_reason}
                                            </div>
                                        ) : null}
                                    </div>

                                    <div className="flex gap-2">
                                        {selected.is_banned ? (
                                            <button
                                                onClick={() =>
                                                    unbanMutation.mutate()
                                                }
                                                className="rounded-lg bg-primary-500 px-3 py-2 text-xs text-white hover:bg-primary-600"
                                            >
                                                Unban
                                            </button>
                                        ) : (
                                            <button
                                                onClick={() =>
                                                    banMutation.mutate()
                                                }
                                                className="rounded-lg border border-red-300 dark:border-red-700 px-3 py-2 text-xs text-red-700 dark:text-red-300 hover:bg-red-50 dark:hover:bg-red-900/20"
                                            >
                                                Ban
                                            </button>
                                        )}
                                    </div>
                                </div>

                                {!selected.is_banned ? (
                                    <div className="mt-3">
                                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                            Ban reason (optional)
                                        </label>
                                        <input
                                            value={banReason}
                                            onChange={(e) =>
                                                setBanReason(e.target.value)
                                            }
                                            placeholder="Spam, harassment, ..."
                                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                                        />
                                    </div>
                                ) : null}
                            </div>

                            <div>
                                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                    Email
                                </label>
                                <input
                                    value={form.email}
                                    onChange={(e) =>
                                        setForm((f) => ({
                                            ...f,
                                            email: e.target.value,
                                        }))
                                    }
                                    className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                    Phone
                                </label>
                                <input
                                    value={form.phone}
                                    onChange={(e) =>
                                        setForm((f) => ({
                                            ...f,
                                            phone: e.target.value,
                                        }))
                                    }
                                    className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                    Username
                                </label>
                                <input
                                    value={form.username}
                                    onChange={(e) =>
                                        setForm((f) => ({
                                            ...f,
                                            username: e.target.value,
                                        }))
                                    }
                                    className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                    Wilaya ID
                                </label>
                                <input
                                    type="number"
                                    min={1}
                                    max={58}
                                    value={form.wilaya_id}
                                    onChange={(e) =>
                                        setForm((f) => ({
                                            ...f,
                                            wilaya_id:
                                                parseInt(e.target.value) || 1,
                                        }))
                                    }
                                    className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                    Reset Password (optional)
                                </label>
                                <input
                                    value={form.password}
                                    onChange={(e) =>
                                        setForm((f) => ({
                                            ...f,
                                            password: e.target.value,
                                        }))
                                    }
                                    placeholder="Leave blank to keep"
                                    className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                                />
                            </div>

                            <button
                                onClick={() => updateMutation.mutate()}
                                disabled={updateMutation.isPending}
                                className="w-full rounded-lg bg-primary-500 px-4 py-2 text-white font-medium hover:bg-primary-600 transition disabled:opacity-60"
                            >
                                {updateMutation.isPending
                                    ? "Saving..."
                                    : "Save Changes"}
                            </button>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
