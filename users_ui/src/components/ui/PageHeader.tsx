import { ReactNode } from 'react';
import Link from 'next/link';
import { ArrowLeft } from 'lucide-react';

interface PageHeaderProps {
    title: string;
    description?: string;
    backHref?: string;
    backLabel?: string;
    action?: ReactNode;
}

/**
 * Shared page heading used across users_ui and admin pages.
 */
export function PageHeader({
    title,
    description,
    backHref,
    backLabel = 'Back',
    action,
}: PageHeaderProps) {
    return (
        <div className="mb-8">
            {backHref && (
                <Link
                    href={backHref}
                    className="inline-flex items-center text-sm text-primary-500 hover:text-primary-600 mb-4"
                >
                    <ArrowLeft className="w-4 h-4 mr-1" />
                    {backLabel}
                </Link>
            )}
            <div className="flex items-center justify-between gap-4">
                <div>
                    <h1 className="text-3xl font-bold text-gray-900 dark:text-white">{title}</h1>
                    {description && (
                        <p className="mt-1 text-gray-600 dark:text-gray-400">{description}</p>
                    )}
                </div>
                {action && <div>{action}</div>}
            </div>
        </div>
    );
}
