import { ReactNode } from 'react';

interface Column<T> {
    key: keyof T | string;
    header: string;
    render?: (row: T) => ReactNode;
    /** optional: additional td class */
    tdClass?: string;
}

interface DataTableProps<T> {
    columns: Column<T>[];
    rows: T[];
    rowKey: (row: T) => string;
    isLoading?: boolean;
    isError?: boolean;
    emptyMessage?: string;
}

/**
 * Generic data table shared across admin pages (Users, Posts, Reports, etc.)
 * Eliminates repeated table/thead/tbody/tr boilerplate.
 */
export function DataTable<T>({
    columns,
    rows,
    rowKey,
    isLoading,
    isError,
    emptyMessage = 'No data.',
}: DataTableProps<T>) {
    if (isLoading) {
        return <p className="py-6 text-gray-600 dark:text-gray-400">Loading...</p>;
    }
    if (isError) {
        return <p className="py-6 text-red-600">Failed to load data.</p>;
    }
    if (rows.length === 0) {
        return <p className="py-6 text-gray-500 dark:text-gray-400">{emptyMessage}</p>;
    }

    return (
        <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
                <thead>
                    <tr className="text-left text-gray-600 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                        {columns.map((col) => (
                            <th
                                key={String(col.key)}
                                className="py-2 pr-4 font-medium"
                            >
                                {col.header}
                            </th>
                        ))}
                    </tr>
                </thead>
                <tbody className="text-gray-800 dark:text-gray-200">
                    {rows.map((row) => (
                        <tr
                            key={rowKey(row)}
                            className="border-b border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-700/30 transition-colors"
                        >
                            {columns.map((col) => (
                                <td
                                    key={String(col.key)}
                                    className={`py-2 pr-4 ${col.tdClass || ''}`}
                                >
                                    {col.render
                                        ? col.render(row)
                                        : String((row as any)[col.key] ?? '—')}
                                </td>
                            ))}
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
}
