"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useQuery } from "@tanstack/react-query";
import { feedApi } from "@/lib/api";
import { TrendingUp } from "lucide-react";
import Link from "next/link";

export function TrendingTopics() {
  const { data: trends, isLoading } = useQuery({
    queryKey: ["trends"],
    queryFn: () => feedApi.getTrends({ limit: 10 }),
  });

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-lg">
          <TrendingUp className="h-5 w-5" />
          Trending Topics
        </CardTitle>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <div className="space-y-3">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="h-12 animate-pulse rounded bg-muted" />
            ))}
          </div>
        ) : (
          <div className="space-y-3">
            {trends?.map((trend) => (
              <Link
                key={trend.topic_id}
                href={`/topic/${trend.topic_id}`}
                className="block rounded-lg p-3 transition-colors hover:bg-accent"
              >
                <div className="flex items-center justify-between">
                  <div className="flex-1">
                    <h3 className="font-medium">{trend.topic_id}</h3>
                    <p className="text-xs text-muted-foreground">
                      {trend.post_count} posts • {trend.unique_users} users
                    </p>
                  </div>
                  <div className="ml-2 flex items-center gap-1 text-sm font-semibold text-primary">
                    <TrendingUp className="h-3 w-3" />
                    {Math.round(trend.trend_score)}
                  </div>
                </div>
                {trend.trend_type === "event" && (
                  <span className="mt-1 inline-block rounded-full bg-primary/10 px-2 py-0.5 text-xs text-primary">
                    Event
                  </span>
                )}
              </Link>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
