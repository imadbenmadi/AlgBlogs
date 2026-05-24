export default function GuidelinesPage() {
    return (
        <div className="container-app py-10">
            <div className="card card-pad">
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                    Community Guidelines
                </h1>
                <p className="mt-3 text-gray-600 dark:text-gray-400">
                    AlgBlogs is designed for constructive, local conversation. Please keep
                    discussions respectful and on-topic.
                </p>

                <ul className="mt-6 space-y-3 text-gray-700 dark:text-gray-300">
                    <li>
                        <span className="font-medium">Be respectful:</span> no harassment, hate, or
                        targeted abuse.
                    </li>
                    <li>
                        <span className="font-medium">Be accurate:</span>
                        don’t knowingly share misinformation.
                    </li>
                    <li>
                        <span className="font-medium">Protect privacy:</span>
                        don’t share sensitive personal data.
                    </li>
                    <li>
                        <span className="font-medium">Keep it legal:</span>
                        don’t post illegal content.
                    </li>
                </ul>

                <p className="mt-6 text-gray-600 dark:text-gray-400">
                    Moderation and safety tooling may be applied to help enforce these guidelines.
                </p>
            </div>
        </div>
    );
}
