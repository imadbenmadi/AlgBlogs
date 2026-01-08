"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useQuery } from "@tanstack/react-query";
import { feedApi } from "@/lib/api";
import { TrendingUp, Users, MessageCircle } from "lucide-react";

export default function TrendingPage() {
  const { data: trends, isLoading } = useQuery({
    queryKey: ["all-trends"],
    queryFn: () => feedApi.getTrends({ limit: 50 }),
  });

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Trending Topics</h1>
        <p className="text-muted-foreground">
          Discover what's popular across Algeria right now
        </p>
      </div>

      {isLoading ? (
        <div className="grid gap-4 md:grid-cols-2">
          {[...Array(6)].map((_, i) => (
            <div key={i} className="h-32 animate-pulse rounded-lg bg-muted" />
          ))}
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {trends?.map((trend, index) => (
            <Card key={trend.topic_id} className="hover:shadow-md transition-shadow">
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <CardTitle className="text-lg">{trend.topic_id}</CardTitle>
                    {trend.wilaya_name && (
                      <p className="text-sm text-muted-foreground mt-1">
                        {trend.wilaya_name}
                      </p>
                    )}
                  </div>
                  <div className="flex items-center gap-1 text-primary">
                    <TrendingUp className="h-4 w-4" />
                    <span className="text-lg font-bold">
                      {Math.round(trend.trend_score)}
                    </span>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <div className="flex items-center justify-between text-sm text-muted-foreground">
                  <div className="flex items-center gap-4">
                    <span className="flex items-center gap-1">
                      <MessageCircle className="h-4 w-4" />
                      {trend.post_count} posts
                    </span>
                    <span className="flex items-center gap-1">
                      <Users className="h-4 w-4" />
                      {trend.unique_users} users
                    </span>
                  </div>
                  {trend.trend_type === "event" && (
                    <span className="rounded-full bg-primary/10 px-2 py-1 text-xs text-primary">
                      Event
                    </span>
                  )}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {trends && trends.length === 0 && (
        <Card>
          <CardContent className="py-12 text-center text-muted-foreground">
            No trending topics found
          </CardContent>
        </Card>
      )}
    </div>
  );
}
