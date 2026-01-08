"use client";

import { FeedList } from "@/components/feed/feed-list";
import { TrendingTopics } from "@/components/feed/trending-topics";

export default function HomePage() {
  // TODO: Get actual user ID from auth session
  const userId = "demo-user";

  return (
    <div className="mx-auto max-w-7xl">
      <div className="mb-6">
        <h1 className="text-3xl font-bold">Your Feed</h1>
        <p className="text-muted-foreground">
          Discover personalized content from across Algeria
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-[1fr_300px]">
        <div>
          <FeedList userId={userId} />
        </div>

        <div className="hidden lg:block">
          <div className="sticky top-20 space-y-4">
            <TrendingTopics />
          </div>
        </div>
      </div>
    </div>
  );
}
