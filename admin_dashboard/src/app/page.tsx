import { DashboardOverview } from "@/components/dashboard/DashboardOverview";

export default function Home() {
    return (
        <div className="p-8">
            <div className="mb-8">
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                    Dashboard Overview
                </h1>
                <p className="text-gray-600 dark:text-gray-400 mt-2">
                    Monitor platform health, pipelines, and key metrics
                </p>
            </div>

            <DashboardOverview />
        </div>
    );
}
