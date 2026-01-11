import { DataSeeder } from "@/components/seed/DataSeeder";

export default function SeedPage() {
    return (
        <div className="p-8">
            <div className="mb-8">
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                    Data Seeding
                </h1>
                <p className="text-gray-600 dark:text-gray-400 mt-2">
                    Generate random test data for the platform
                </p>
            </div>

            <DataSeeder />
        </div>
    );
}
