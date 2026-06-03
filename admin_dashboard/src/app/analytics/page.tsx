'use client';

import { useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { adminApi } from '@/lib/api';
import { StatCard } from '@/components/ui/StatCard';
import { DataTable } from '@/components/ui/DataTable';
import { AdminCard } from '@/components/ui/AdminCard';
import { AdminPageHeader } from '@/components/ui/AdminPageHeader';

type AnalyticsOverview = {
    window_hours: number;
    total_events: number;
    active_users: number;
    events_by_name: Record<string, number>;
};

type AnalyticsAdoption = {
    window_hours: number;
    since: string;
    adoption: Record<string, { events: number; users: number }>;
};

type AnalyticsModeration = {
    window_hours: number;
    since: string;
    events_by_name: Record<string, number>;
};

export default function AnalyticsPage() {
    const overviewQuery = useQuery({
        queryKey: ['admin', 'analytics', 'overview'],
        queryFn: async () => {
            const res = await adminApi.get<AnalyticsOverview>('/admin/analytics/overview', {
                params: { window_hours: 24 },
            });
            return res.data;
        },
        retry: false,
    });

    const adoptionQuery = useQuery({
        queryKey: ['admin', 'analytics', 'adoption'],
        queryFn: async () => {
            const res = await adminApi.get<AnalyticsAdoption>('/admin/analytics/adoption', {
                params: { window_hours: 24 },
            });
            return res.data;
        },
        retry: false,
    });

    const moderationQuery = useQuery({
        queryKey: ['admin', 'analytics', 'moderation'],
        queryFn: async () => {
            const res = await adminApi.get<AnalyticsModeration>('/admin/analytics/moderation', {
                params: { window_hours: 24 },
            });
            return res.data;
        },
        retry: false,
    });

    const topEvents = useMemo(() => {
        const data = overviewQuery.data;
        if (!data?.events_by_name) return [] as Array<{ name: string; count: number }>;
        return Object.entries(data.events_by_name)
            .map(([name, count]) => ({ name, count }))
            .slice(0, 25);
    }, [overviewQuery.data]);

    const topAdoption = useMemo(() => {
        const data = adoptionQuery.data;
        const entries = data?.adoption ? Object.entries(data.adoption) : [];
        return entries
            .sort((a, b) => (b[1]?.events || 0) - (a[1]?.events || 0))
            .slice(0, 20)
            .map(([name, v]) => ({ name, events: v?.events ?? 0, users: v?.users ?? 0 }));
    }, [adoptionQuery.data]);

    const topModeration = useMemo(() => {
        const data = moderationQuery.data;
        const entries = data?.events_by_name ? Object.entries(data.events_by_name) : [];
        return entries
            .sort((a, b) => (b[1] || 0) - (a[1] || 0))
            .slice(0, 20)
            .map(([name, count]) => ({ name, count }));
    }, [moderationQuery.data]);

    const refreshAll = () => {
        overviewQuery.refetch();
        adoptionQuery.refetch();
        moderationQuery.refetch();
    };

    return (
        <div className="space-y-6">
            <AdminPageHeader
                title="Analytics"
                description="Unified product analytics based on canonical events."
                action={
                    <button
                        onClick={refreshAll}
                        className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Refresh
                    </button>
                }
            />

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <StatCard
                    label="Events (24h)"
                    value={overviewQuery.data?.total_events}
                />
                <StatCard
                    label="Active users (24h)"
                    value={overviewQuery.data?.active_users}
                />
                <StatCard
                    label="Window"
                    value={`${overviewQuery.data?.window_hours ?? 24}h`}
                />
            </div>

            <AdminCard title="Top events">
                <DataTable
                    columns={[
                        { key: 'name', header: 'Event', tdClass: 'font-mono text-xs' },
                        { key: 'count', header: 'Count' },
                    ]}
                    rows={topEvents}
                    rowKey={(r) => r.name}
                    isLoading={overviewQuery.isLoading}
                    isError={overviewQuery.isError}
                    emptyMessage="No events recorded yet."
                />
            </AdminCard>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <AdminCard title="Feature adoption (24h)">
                    <DataTable
                        columns={[
                            { key: 'name', header: 'Event', tdClass: 'font-mono text-xs' },
                            { key: 'events', header: 'Events' },
                            { key: 'users', header: 'Users' },
                        ]}
                        rows={topAdoption}
                        rowKey={(r) => r.name}
                        isLoading={adoptionQuery.isLoading}
                        isError={adoptionQuery.isError}
                        emptyMessage="No adoption data yet."
                    />
                </AdminCard>

                <AdminCard title="Moderation signals (24h)">
                    <DataTable
                        columns={[
                            { key: 'name', header: 'Event', tdClass: 'font-mono text-xs' },
                            { key: 'count', header: 'Count' },
                        ]}
                        rows={topModeration}
                        rowKey={(r) => r.name}
                        isLoading={moderationQuery.isLoading}
                        isError={moderationQuery.isError}
                        emptyMessage="No moderation events yet."
                    />
                </AdminCard>
            </div>
        </div>
    );
}
