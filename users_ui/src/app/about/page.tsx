export default function AboutPage() {
    return (
        <div className="container-app py-10">
            <div className="card card-pad">
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">About AlgBlogs</h1>
                <p className="mt-3 text-gray-600 dark:text-gray-400">
                    AlgBlogs is a community blogging platform built around Algeria’s 58 wilayas. It
                    helps readers discover trending topics and gives creators a simple place to
                    publish posts, share perspectives, and engage in discussion.
                </p>
                <p className="mt-4 text-gray-600 dark:text-gray-400">
                    This project includes a production-grade data platform (Airflow orchestration +
                    Databricks pipelines + data quality gates) and an application layer (API + user
                    and admin UIs).
                </p>
            </div>
        </div>
    );
}
