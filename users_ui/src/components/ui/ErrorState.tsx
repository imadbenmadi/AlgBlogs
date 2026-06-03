import { AlertTriangle } from 'lucide-react';

interface ErrorStateProps {
    message?: string;
    onRetry?: () => void;
}

/**
 * Shared error display used when queries fail.
 */
export function ErrorState({
    message = 'Something went wrong. Please try again.',
    onRetry,
}: ErrorStateProps) {
    return (
        <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-xl p-8 text-center">
            <AlertTriangle className="w-8 h-8 text-red-500 mx-auto mb-3" />
            <p className="text-red-700 dark:text-red-300 font-medium">{message}</p>
            {onRetry && (
                <button
                    onClick={onRetry}
                    className="mt-4 btn btn-outline text-sm"
                >
                    Try again
                </button>
            )}
        </div>
    );
}
