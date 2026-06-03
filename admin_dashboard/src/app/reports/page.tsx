'use client';

import { useQuery } from '@tanstack/react-query';
import { adminApi } from '@/lib/api';
import { StatCard } from '@/components/ui/StatCard';
import { DataTable } from '@/components/ui/DataTable';
import { AdminCard } from '@/components/ui/AdminCard';
import { AdminPageHeader } from '@/components/ui/AdminPageHeader';
import { StatusBadge } from '@/components/ui/StatusBadge';

type LoginItem = {
    id: string;
    admin_email: string;
    ip?: string | null;
    user_agent?: string | null;
    success: boolean;
    created_at: string;
};

type Analysis = {
    total_attempts: number;
    successful_attempts: number;
    failed_attempts: number;
    last_success_at?: string | null;
};

export default function ReportsPage() {
    const historyQuery = useQuery({
        queryKey: ['admin', 'login-history'],
        queryFn: async () => {
            const res = await adminApi.get<LoginItem[]>('/admin/auth/login-history', {
                params: { limit: 50 },
            });
            return res.data;
        },
        retry: false,
    });

    const analysisQuery = useQuery({
        queryKey: ['admin', 'login-analysis'],
        queryFn: async () => {
            const res = await adminApi.get<Analysis>('/admin/auth/analysis');
            return res.data;
        },
        retry: false,
    });

    return (
        <div className="space-y-6">
            <AdminPageHeader
                title="Reports"
                description="Admin login history and security overview."
            />

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <StatCard label="Total attempts" value={analysisQuery.data?.total_attempts} />
                <StatCard
                    label="Successful"
                    value={analysisQuery.data?.successful_attempts}
                    valueClass="text-green-600 dark:text-green-400"
                />
                <StatCard
                    label="Failed"
                    value={analysisQuery.data?.failed_attempts}
                    valueClass={
                        (analysisQuery.data?.failed_attempts ?? 0) > 0
                            ? 'text-red-600 dark:text-red-400'
                            : undefined
                    }
                />
            </div>

            <AdminCard title="Recent admin logins">
                <DataTable
                    columns={[
                        {
                            key: 'created_at',
                            header: 'Time',
                            render: (r) => (
                                <span className="whitespace-nowrap">
                                    {new Date(r.created_at).toLocaleString()}
                                </span>
                            ),
                        },
                        { key: 'admin_email', header: 'Email' },
                        {
                            key: 'ip',
                            header: 'IP',
                            render: (r) => <span>{r.ip || 'â€”'}</span>,
                        },
                        {
                            key: 'success',
                            header: 'Result',
                            render: (r) => (
                                <StatusBadge
                                    label={r.success ? 'SUCCESS' : 'FAIL'}
                                    variant={r.success ? 'success' : 'danger'}
                                />
                            ),
                        },
                    ]}
                    rows={historyQuery.data || []}
                    rowKey={(r) => r.id}
                    isLoading={historyQuery.isLoading}
                    isError={historyQuery.isError}
                    emptyMessage="No login history yet."
                />
            </AdminCard>
        </div>
    );
}
