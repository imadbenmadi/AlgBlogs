import { ReactNode } from 'react';

interface AdminPageHeaderProps {
    title: string;
    description?: string;
    action?: ReactNode;
}

/**
 * Consistent heading block used across all admin pages.
 * Replaces the repeated <div><h1/><p/></div> pattern.
 */
export function AdminPageHeader({ title, description, action }: AdminPageHeaderProps) {
    return (
        <div className="flex items-start justify-between gap-4">
            <div>
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">{title}</h1>
                {description && (
                    <p className="text-gray-600 dark:text-gray-400 mt-2">{description}</p>
                )}
            </div>
            {action && <div className="flex-shrink-0">{action}</div>}
        </div>
    );
}
