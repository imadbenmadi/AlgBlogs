import Link from "next/link";

export default function TopicPage({ params }: { params: { topicId: string } }) {
    return (
        <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
            <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
                <div className="flex items-center justify-between gap-4">
                    <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
                        Topic: {params.topicId}
                    </h1>
                    <Link
                        href="/trending"
                        className="text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Back to Trending
                    </Link>
                </div>
                <p className="mt-3 text-gray-600 dark:text-gray-400">
                    Topic detail view is a placeholder for now.
                </p>
            </div>
        </div>
    );
}
