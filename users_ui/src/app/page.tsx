import { Feed } from "@/components/feed/Feed";
import { TrendingSidebar } from "@/components/trending/TrendingSidebar";
import { HeroSection } from "@/components/home/HeroSection";

export default function Home() {
    return (
        <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
            <HeroSection />

            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                    {/* Main Feed */}
                    <div className="lg:col-span-2">
                        <Feed />
                    </div>

                    {/* Sidebar */}
                    <div className="lg:col-span-1">
                        <TrendingSidebar />
                    </div>
                </div>
            </div>
        </div>
    );
}
