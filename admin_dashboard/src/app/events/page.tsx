"use client";

import { useMemo, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api";

type ManualEvent = {
    event_id: string;
    event_type: string;
    title: string;
    start_time: string;
    end_time: string;
    wilaya_id?: number | null;
    keywords: string[];
    priority: number;
    created_at: string;
};

export default function EventsPage() {
    const [eventType, setEventType] = useState("football");
    const [title, setTitle] = useState("");
    const [startTime, setStartTime] = useState("");
    const [endTime, setEndTime] = useState("");
    const [wilayaId, setWilayaId] = useState<string>("");
    const [keywords, setKeywords] = useState("");
    const [priority, setPriority] = useState<number>(3);

    const keywordList = useMemo(() => {
        return keywords
            .split(",")
            .map((k) => k.trim())
            .filter(Boolean);
    }, [keywords]);

    const eventsQuery = useQuery({
        queryKey: ["manual-events"],
        queryFn: async () => {
            const res = await adminApi.get("/admin/events");
            return res.data as ManualEvent[];
        },
        refetchInterval: 30000,
    });

    const createMutation = useMutation({
        mutationFn: async () => {
            const body = {
                event_type: eventType,
                title,
                start_time: startTime,
                end_time: endTime,
                wilaya_id: wilayaId ? Number(wilayaId) : null,
                keywords: keywordList,
                priority,
            };
            const res = await adminApi.post("/admin/events", body);
            return res.data as ManualEvent;
        },
        onSuccess: () => {
            setTitle("");
            setStartTime("");
            setEndTime("");
            setWilayaId("");
            setKeywords("");
            setPriority(3);
            eventsQuery.refetch();
        },
    });

    const deleteMutation = useMutation({
        mutationFn: async (eventId: string) => {
            await adminApi.delete(`/admin/events/${eventId}`);
        },
        onSuccess: () => eventsQuery.refetch(),
    });

    return (
        <div className="space-y-6">
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <h1 className="text-xl font-semibold text-gray-900 dark:text-white">
                    Manual Events
                </h1>
                <p className="mt-1 text-sm text-gray-600 dark:text-gray-400">
                    Create events that can drive trend detection.
                </p>

                <div className="mt-6 grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                            Event Type
                        </label>
                        <select
                            value={eventType}
                            onChange={(e) => setEventType(e.target.value)}
                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                        >
                            <option value="football">football</option>
                            <option value="politics">politics</option>
                            <option value="local">local</option>
                            <option value="custom">custom</option>
                        </select>
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                            Priority (1-10)
                        </label>
                        <input
                            type="number"
                            min={1}
                            max={10}
                            value={priority}
                            onChange={(e) =>
                                setPriority(Number(e.target.value) || 1)
                            }
                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                        />
                    </div>

                    <div className="md:col-span-2">
                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                            Title
                        </label>
                        <input
                            value={title}
                            onChange={(e) => setTitle(e.target.value)}
                            placeholder="Algeria vs Tunisia Match"
                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                            Start Time
                        </label>
                        <input
                            type="datetime-local"
                            value={startTime}
                            onChange={(e) => setStartTime(e.target.value)}
                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                            End Time
                        </label>
                        <input
                            type="datetime-local"
                            value={endTime}
                            onChange={(e) => setEndTime(e.target.value)}
                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                            Wilaya ID (optional)
                        </label>
                        <input
                            type="number"
                            min={1}
                            max={58}
                            value={wilayaId}
                            onChange={(e) => setWilayaId(e.target.value)}
                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                        />
                    </div>

                    <div className="md:col-span-2">
                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                            Keywords (comma separated)
                        </label>
                        <input
                            value={keywords}
                            onChange={(e) => setKeywords(e.target.value)}
                            placeholder="algeria, tunisia, match, football"
                            className="mt-1 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-gray-900 dark:text-white"
                        />
                    </div>
                </div>

                <button
                    onClick={() => createMutation.mutate()}
                    disabled={
                        createMutation.isPending ||
                        !title ||
                        !startTime ||
                        !endTime
                    }
                    className="mt-6 w-full rounded-lg bg-primary-500 px-4 py-2 text-white font-medium hover:bg-primary-600 transition disabled:opacity-60"
                >
                    {createMutation.isPending ? "Creating..." : "Create Event"}
                </button>

                {createMutation.isError && (
                    <div className="mt-4 rounded-lg border border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-900/20 p-3 text-sm text-red-700 dark:text-red-300">
                        {(createMutation.error as any)?.response?.data
                            ?.detail || "Failed to create event"}
                    </div>
                )}
            </div>

            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <div className="flex items-center justify-between">
                    <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                        Events
                    </h2>
                    <button
                        onClick={() => eventsQuery.refetch()}
                        className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Refresh
                    </button>
                </div>

                {eventsQuery.isLoading ? (
                    <p className="mt-4 text-gray-600 dark:text-gray-400">
                        Loading...
                    </p>
                ) : eventsQuery.isError ? (
                    <p className="mt-4 text-red-600">Failed to load events.</p>
                ) : (eventsQuery.data?.length || 0) === 0 ? (
                    <p className="mt-4 text-gray-600 dark:text-gray-400">
                        No events yet.
                    </p>
                ) : (
                    <div className="mt-4 overflow-x-auto">
                        <table className="min-w-full text-sm">
                            <thead>
                                <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                                    <th className="py-2 pr-4">Title</th>
                                    <th className="py-2 pr-4">Type</th>
                                    <th className="py-2 pr-4">Window</th>
                                    <th className="py-2 pr-4">Priority</th>
                                    <th className="py-2 pr-4"></th>
                                </tr>
                            </thead>
                            <tbody className="text-gray-900 dark:text-white">
                                {eventsQuery.data?.map((e: ManualEvent) => (
                                    <tr
                                        key={e.event_id}
                                        className="border-b border-gray-100 dark:border-gray-700/60"
                                    >
                                        <td className="py-2 pr-4">{e.title}</td>
                                        <td className="py-2 pr-4">
                                            {e.event_type}
                                        </td>
                                        <td className="py-2 pr-4 text-xs text-gray-700 dark:text-gray-300">
                                            {new Date(
                                                e.start_time
                                            ).toLocaleString()}{" "}
                                            →{" "}
                                            {new Date(
                                                e.end_time
                                            ).toLocaleString()}
                                        </td>
                                        <td className="py-2 pr-4">
                                            {e.priority}
                                        </td>
                                        <td className="py-2 pr-4">
                                            <button
                                                onClick={() =>
                                                    deleteMutation.mutate(
                                                        e.event_id
                                                    )
                                                }
                                                disabled={
                                                    deleteMutation.isPending
                                                }
                                                className="text-sm text-red-600 hover:text-red-700"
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
        </div>
    );
}
