import { DataSeeder } from '@/components/seed/DataSeeder';
import { AdminPageHeader } from '@/components/ui/AdminPageHeader';

export default function SeedPage() {
    return (
        <div className="space-y-6">
            <AdminPageHeader
                title="Data Seeding"
                description="Generate random test data for the platform"
            />

            <DataSeeder />
        </div>
    );
}
