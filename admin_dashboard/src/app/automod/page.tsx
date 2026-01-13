"use client";

import { useMemo, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";

type AutomodRule = {
    id: string;
    pattern: string;
    applies_to: "posts" | "comments";
    action: "flag" | "block";
    enabled: boolean;
    created_at: string;
    created_by?: string | null;
};

export default function AutomodPage() {
    const [pattern, setPattern] = useState("");
    const [appliesTo, setAppliesTo] = useState<"posts" | "comments">("posts");
    const [action, setAction] = useState<"flag" | "block">("flag");
    const [enabled, setEnabled] = useState(true);

    const rulesQuery = useQuery({
        queryKey: ["admin", "automod", "rules"],
        queryFn: async () => {
            const res = await adminApi.get<AutomodRule[]>(
                "/admin/automod/rules"
            );
            return res.data;
        },
        retry: false,
    });

    const createMutation = useMutation({
        mutationFn: async () => {
            const res = await adminApi.post<AutomodRule>(
                "/admin/automod/rules",
                {
                    pattern: pattern.trim(),
                    applies_to: appliesTo,
                    action,
                    enabled,
                }
            );
            return res.data;
        },
        onSuccess: () => {
            setPattern("");
            rulesQuery.refetch();
        },
    });

    const toggleMutation = useMutation({
        mutationFn: async ({
            id,
            nextEnabled,
        }: {
            id: string;
            nextEnabled: boolean;
        }) => {
            const res = await adminApi.patch<AutomodRule>(
                `/admin/automod/rules/${encodeURIComponent(id)}`,
                { enabled: nextEnabled }
            );
            return res.data;
        },
        onSuccess: () => {
            rulesQuery.refetch();
        },
    });

    const deleteMutation = useMutation({
        mutationFn: async (id: string) => {
            const res = await adminApi.delete(
                `/admin/automod/rules/${encodeURIComponent(id)}`
            );
            return res.data;
        },
        onSuccess: () => {
            rulesQuery.refetch();
        },
    });

    const rules = useMemo(() => rulesQuery.data || [], [rulesQuery.data]);

    return (
        <div className="p-8 space-y-6">
            <div>
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                    Automod
                </h1>
                <p className="text-gray-600 dark:text-gray-400 mt-2">
                    Manage keyword/regex rules enforced on post/comment
                    creation.
                </p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-2 bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                    <div className="flex items-center justify-between">
                        <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                            Rules
                        </h2>
                        <button
                            onClick={() => rulesQuery.refetch()}
                            className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                        >
                            Refresh
                        </button>
                    </div>

                    {rulesQuery.isLoading ? (
                        <p className="mt-4 text-gray-600 dark:text-gray-400">
                            Loading...
                        </p>
                    ) : rulesQuery.isError ? (
                        <p className="mt-4 text-red-600">
                            Failed to load rules.
                        </p>
                    ) : rules.length === 0 ? (
                        <p className="mt-4 text-gray-600 dark:text-gray-400">
                            No rules yet.
                        </p>
                    ) : (
                        <div className="mt-4 overflow-x-auto">
                            <table className="min-w-full text-sm">
                                <thead>
                                    <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                                        <th className="py-2 pr-4">Enabled</th>
                                        <th className="py-2 pr-4">
                                            Applies To
                                        </th>
                                        <th className="py-2 pr-4">Action</th>
                                        <th className="py-2 pr-4">Pattern</th>
                                        <th className="py-2 pr-4">Created</th>
                                        <th className="py-2 pr-4"></th>
                                    </tr>
                                </thead>
                                <tbody className="text-gray-800 dark:text-gray-200">
                                    {rules.map((r) => (
                                        <tr
                                            key={r.id}
                                            className="border-b border-gray-200 dark:border-gray-700"
                                        >
                                            <td className="py-2 pr-4">
                                                <button
                                                    onClick={() =>
                                                        toggleMutation.mutate({
                                                            id: r.id,
                                                            nextEnabled:
                                                                !r.enabled,
                                                        })
                                                    }
                                                    className={`rounded-lg px-3 py-1 text-xs font-medium transition ${
                                                        r.enabled
                                                            ? "bg-primary-500 text-white hover:bg-primary-600"
                                                            : "border border-gray-300 dark:border-gray-600 hover:bg-gray-50 dark:hover:bg-gray-900/30"
                                                    }`}
                                                >
                                                    {r.enabled ? "On" : "Off"}
                                                </button>
                                            </td>
                                            <td className="py-2 pr-4">
                                                {r.applies_to}
                                            </td>
                                            <td className="py-2 pr-4">
                                                {r.action}
                                            </td>
                                            <td className="py-2 pr-4 font-mono text-xs">
                                                {r.pattern}
                                            </td>
                                            <td className="py-2 pr-4 whitespace-nowrap">
                                                {r.created_at
                                                    ? new Date(
                                                          r.created_at
                                                      ).toLocaleString()
                                                    : "—"}
                                            </td>
                                            <td className="py-2 pr-4">
                                                <button
                                                    onClick={() =>
                                                        deleteMutation.mutate(
                                                            r.id
                                                        )
                                                    }
                                                    className="rounded-lg border border-red-300 dark:border-red-700 px-3 py-1 text-xs text-red-700 dark:text-red-300 hover:bg-red-50 dark:hover:bg-red-900/20"
                                                >
                                                    Delete
                                                </button>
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
                        Create Rule
                    </h2>

                    <div className="mt-4 space-y-3">
                        <div>
                            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                Regex Pattern
                            </label>
                            <input
                                value={pattern}
                                onChange={(e) => setPattern(e.target.value)}
                                placeholder="e.g. (spammy\s+phrase|badword)"
                                className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                            />
                            <p className="mt-1 text-xs text-gray-500 dark:text-gray-400">
                                Patterns are evaluated case-insensitively.
                            </p>
                        </div>

                        <div className="grid grid-cols-2 gap-3">
                            <div>
                                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                    Applies To
                                </label>
                                <select
                                    value={appliesTo}
                                    onChange={(e) =>
                                        setAppliesTo(
                                            e.target.value as
                                                | "posts"
                                                | "comments"
                                        )
                                    }
                                    className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                                >
                                    <option value="posts">posts</option>
                                    <option value="comments">comments</option>
                                </select>
                            </div>

                            <div>
                                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                                    Action
                                </label>
                                <select
                                    value={action}
                                    onChange={(e) =>
                                        setAction(
                                            e.target.value as "flag" | "block"
                                        )
                                    }
                                    className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                                >
                                    <option value="flag">flag</option>
                                    <option value="block">block</option>
                                </select>
                            </div>
                        </div>

                        <label className="inline-flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300">
                            <input
                                type="checkbox"
                                checked={enabled}
                                onChange={(e) => setEnabled(e.target.checked)}
                            />
                            Enabled
                        </label>

                        <button
                            onClick={() => createMutation.mutate()}
                            disabled={
                                !pattern.trim() || createMutation.isPending
                            }
                            className="w-full rounded-lg bg-primary-500 px-4 py-2 text-white font-medium hover:bg-primary-600 transition disabled:opacity-50"
                        >
                            Create
                        </button>

                        {createMutation.isError ? (
                            <p className="text-sm text-red-600">
                                Failed to create rule.
                            </p>
                        ) : null}
                    </div>
                </div>
            </div>
        </div>
    );
}
