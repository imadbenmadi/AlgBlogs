import { ReactNode } from 'react';

interface StatCardProps {
    label: string;
    value: string | number | null | undefined;
    icon?: ReactNode;
    /** optional: e.g. "text-green-600" */
    valueClass?: string;
}

/**
 * KPI metric card — used across Analytics, Reports, Community-Health etc.
 * Replaces the copy-pasted bg-white/rounded-lg/shadow-sm/p-6 pattern.
 */
export function StatCard({ label, value, icon, valueClass }: StatCardProps) {
    return (
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6 flex flex-col gap-2">
            <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600 dark:text-gray-400">{label}</span>
                {icon && <span className="text-gray-400 dark:text-gray-500">{icon}</span>}
            </div>
            <div className={`text-3xl font-bold text-gray-900 dark:text-white ${valueClass || ''}`}>
                {value ?? '—'}
            </div>
        </div>
    );
}
