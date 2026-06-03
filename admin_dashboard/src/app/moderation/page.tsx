'use client';

import { useMutation, useQuery } from '@tanstack/react-query';
import { adminApi } from '@/lib/api';
import { AdminCard } from '@/components/ui/AdminCard';
import { AdminPageHeader } from '@/components/ui/AdminPageHeader';
import { DataTable } from '@/components/ui/DataTable';
import { StatusBadge, moderationVariant } from '@/components/ui/StatusBadge';

type ReportItem = {
    post_id: string;
    reports: number;
    last_reason?: string | null;
    last_reported_at?: string | null;
    post_title?: string | null;
    moderation_status: string;
};

export default function ModerationPage() {
    const reportsQuery = useQuery({
        queryKey: ['admin', 'moderation', 'reports'],
        queryFn: async () => {
            const res = await adminApi.get<ReportItem[]>('/admin/moderation/reports', {
                params: { limit: 100 },
            });
            return res.data;
        },
        retry: false,
        refetchInterval: 30000,
    });

    const resolveMutation = useMutation({
        mutationFn: async (postId: string) => {
            const res = await adminApi.post(
                `/admin/moderation/reports/${encodeURIComponent(postId)}/resolve`,
            );
            return res.data;
        },
        onSuccess: () => reportsQuery.refetch(),
    });

    const setPostStatus = useMutation({
        mutationFn: async ({ postId, status }: { postId: string; status: string }) => {
            const res = await adminApi.patch(`/admin/posts/${encodeURIComponent(postId)}`, {
                moderation_status: status,
            });
            return res.data;
        },
        onSuccess: () => reportsQuery.refetch(),
    });

    return (
        <div className="space-y-6">
            <AdminPageHeader
                title="Moderation"
                description="Real moderation queue based on report events."
            />

            <AdminCard
                title="Reported Posts"
                action={
                    <button
                        onClick={() => reportsQuery.refetch()}
                        className="text-sm text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Refresh
                    </button>
                }
            >
                <DataTable
                    columns={[
                        {
                            key: 'post_title',
                            header: 'Post',
                            render: (r) => (
                                <div>
                                    <div className="font-medium max-w-[360px] truncate">
                                        {r.post_title || r.post_id}
                                    </div>
                                    <div className="text-xs text-gray-500 dark:text-gray-400 font-mono">
                                        {r.post_id}
                                    </div>
                                </div>
                            ),
                        },
                        {
                            key: 'reports',
                            header: 'Reports',
                            render: (r) => <span>{r.reports.toLocaleString()}</span>,
                        },
                        {
                            key: 'last_reason',
                            header: 'Last reason',
                            render: (r) => <span>{r.last_reason || 'â€”'}</span>,
                        },
                        {
                            key: 'moderation_status',
                            header: 'Status',
                            render: (r) => (
                                <StatusBadge
                                    label={r.moderation_status || 'active'}
                                    variant={moderationVariant(r.moderation_status)}
                                />
                            ),
                        },
                        {
                            key: 'post_id',
                            header: 'Actions',
                            render: (r) => (
                                <div className="flex gap-2">
                                    <button
                                        onClick={() =>
                                            setPostStatus.mutate({
                                                postId: r.post_id,
                                                status: 'hidden',
                                            })
                                        }
                                        className="rounded-lg border border-gray-300 dark:border-gray-600 px-3 py-1 text-xs hover:bg-gray-50 dark:hover:bg-gray-900/30"
                                    >
                                        Hide
                                    </button>
                                    <button
                                        onClick={() =>
                                            setPostStatus.mutate({
                                                postId: r.post_id,
                                                status: 'deleted',
                                            })
                                        }
                                        className="rounded-lg border border-red-300 dark:border-red-700 px-3 py-1 text-xs text-red-700 dark:text-red-300 hover:bg-red-50 dark:hover:bg-red-900/20"
                                    >
                                        Delete
                                    </button>
                                    <button
                                        onClick={() => resolveMutation.mutate(r.post_id)}
                                        className="rounded-lg bg-primary-500 px-3 py-1 text-xs text-white hover:bg-primary-600"
                                    >
                                        Resolve
                                    </button>
                                </div>
                            ),
                        },
                    ]}
                    rows={reportsQuery.data || []}
                    rowKey={(r) => r.post_id}
                    isLoading={reportsQuery.isLoading}
                    isError={reportsQuery.isError}
                    emptyMessage="No open reports."
                />
            </AdminCard>
        </div>
    );
}
