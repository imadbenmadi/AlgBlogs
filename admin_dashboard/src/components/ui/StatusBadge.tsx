type BadgeVariant = 'success' | 'danger' | 'warning' | 'info' | 'neutral' | 'purple';

interface StatusBadgeProps {
    label: string;
    variant?: BadgeVariant;
}

const VARIANT_CLASSES: Record<BadgeVariant, string> = {
    success: 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400',
    danger: 'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400',
    warning: 'bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 dark:text-yellow-400',
    info: 'bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-400',
    neutral: 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300',
    purple: 'bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-400',
};

/**
 * Colored pill badge for statuses (active, banned, flagged, etc.)
 * across admin tables.
 */
export function StatusBadge({ label, variant = 'neutral' }: StatusBadgeProps) {
    return (
        <span
            className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${VARIANT_CLASSES[variant]}`}
        >
            {label}
        </span>
    );
}

/** Determine a variant from a moderation_status string */
export function moderationVariant(status: string): BadgeVariant {
    switch (status) {
        case 'active':
            return 'success';
        case 'flagged':
        case 'reported':
            return 'warning';
        case 'hidden':
        case 'removed':
        case 'blocked':
            return 'danger';
        case 'resolved':
            return 'info';
        default:
            return 'neutral';
    }
}
