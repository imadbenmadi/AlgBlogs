"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { useQuery } from "@tanstack/react-query";
import { moderationApi } from "@/lib/api";
import { AlertTriangle, CheckCircle, XCircle } from "lucide-react";

export default function ModerationPage() {
  const { data: queue, isLoading } = useQuery({
    queryKey: ["moderation-queue"],
    queryFn: () => moderationApi.getQueue({ limit: 50 }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Moderation Queue</h1>
        <p className="text-muted-foreground">
          Review and moderate flagged content
        </p>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-24 animate-pulse rounded-lg bg-muted" />
          ))}
        </div>
      ) : queue && queue.length > 0 ? (
        <div className="space-y-3">
          {queue.map((item) => (
            <Card key={item.content_id}>
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div>
                    <CardTitle className="text-base">
                      {item.content_type.charAt(0).toUpperCase() +
                        item.content_type.slice(1)}{" "}
                      #{item.content_id.slice(0, 8)}
                    </CardTitle>
                    <p className="text-sm text-muted-foreground">
                      {new Date(item.created_at).toLocaleString()}
                    </p>
                  </div>
                  <AlertTriangle className="h-5 w-5 text-orange-500" />
                </div>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex gap-4 text-sm">
                    <div>
                      <span className="text-muted-foreground">Toxicity:</span>{" "}
                      <span className="font-medium">
                        {Math.round(item.toxicity_score * 100)}%
                      </span>
                    </div>
                    <div>
                      <span className="text-muted-foreground">Hate:</span>{" "}
                      <span className="font-medium">
                        {Math.round(item.hate_score * 100)}%
                      </span>
                    </div>
                    <div>
                      <span className="text-muted-foreground">Violence:</span>{" "}
                      <span className="font-medium">
                        {Math.round(item.violence_score * 100)}%
                      </span>
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <Button size="sm" variant="outline" className="text-green-600">
                      <CheckCircle className="mr-2 h-4 w-4" />
                      Allow
                    </Button>
                    <Button size="sm" variant="outline" className="text-red-600">
                      <XCircle className="mr-2 h-4 w-4" />
                      Remove
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <Card>
          <CardContent className="py-12 text-center text-muted-foreground">
            No items in moderation queue
          </CardContent>
        </Card>
      )}
    </div>
  );
}
