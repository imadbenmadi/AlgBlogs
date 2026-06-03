import { DashboardOverview } from '@/components/dashboard/DashboardOverview';
import { AdminPageHeader } from '@/components/ui/AdminPageHeader';

export default function Home() {
    return (
        <div className="space-y-6">
            <AdminPageHeader
                title="Dashboard Overview"
                description="Monitor platform health, pipelines, and key metrics"
            />

            <DashboardOverview />
        </div>
    );
}
