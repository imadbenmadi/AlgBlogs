import { ReactNode } from 'react';

interface EmptyStateProps {
    title?: string;
    message?: string;
    action?: ReactNode;
}

/**
 * Consistent "no content" placeholder used across list pages.
 */
export function EmptyState({ title = 'Nothing here yet', message, action }: EmptyStateProps) {
    return (
        <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-12 text-center">
            <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">{title}</h3>
            {message && <p className="text-gray-600 dark:text-gray-400 mb-4">{message}</p>}
            {action && <div className="mt-4">{action}</div>}
        </div>
    );
}
