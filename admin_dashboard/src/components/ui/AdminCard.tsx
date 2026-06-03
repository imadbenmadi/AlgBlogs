interface CardProps {
    children: React.ReactNode;
    className?: string;
    title?: string;
    action?: React.ReactNode;
    noPad?: boolean;
}

/**
 * Standard white/dark card shell used across admin pages.
 * Replaces the repeated bg-white/rounded-lg/shadow-sm/border/p-6 pattern.
 */
export function AdminCard({ children, className = '', title, action, noPad }: CardProps) {
    return (
        <div
            className={`bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 ${
                noPad ? '' : 'p-6'
            } ${className}`}
        >
            {(title || action) && (
                <div className={`flex items-center justify-between ${noPad ? 'p-6 pb-0' : 'mb-4'}`}>
                    {title && (
                        <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                            {title}
                        </h2>
                    )}
                    {action && <div className="flex items-center gap-2">{action}</div>}
                </div>
            )}
            <div className={noPad && (title || action) ? 'p-6 pt-4' : ''}>{children}</div>
        </div>
    );
}
