import { ReactNode } from 'react';

interface PageShellProps {
    /** bg + min-h wrapper */
    children: ReactNode;
    /** max-w-* class override, default max-w-7xl */
    maxWidth?: string;
}

/**
 * Consistent page wrapper used across all users_ui pages.
 * Removes the need to repeat bg/padding/min-height boilerplate.
 */
export function PageShell({ children, maxWidth = 'max-w-7xl' }: PageShellProps) {
    return (
        <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
            <div className={`${maxWidth} mx-auto px-4 sm:px-6 lg:px-8 py-10`}>{children}</div>
        </div>
    );
}
