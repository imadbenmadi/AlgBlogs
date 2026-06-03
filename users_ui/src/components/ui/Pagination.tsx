interface PaginationProps {
    page: number;
    hasMore: boolean;
    onPrev: () => void;
    onNext: () => void;
    isLoading?: boolean;
}

/**
 * Simple prev / next pagination bar used across list pages.
 */
export function Pagination({ page, hasMore, onPrev, onNext, isLoading }: PaginationProps) {
    return (
        <div className="flex items-center justify-between mt-8">
            <button
                onClick={onPrev}
                disabled={page === 1 || isLoading}
                className="btn btn-outline disabled:opacity-40 disabled:cursor-not-allowed"
            >
                ← Previous
            </button>
            <span className="text-sm text-gray-600 dark:text-gray-400">Page {page}</span>
            <button
                onClick={onNext}
                disabled={!hasMore || isLoading}
                className="btn btn-outline disabled:opacity-40 disabled:cursor-not-allowed"
            >
                Next →
            </button>
        </div>
    );
}
