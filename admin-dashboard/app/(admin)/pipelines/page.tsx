"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { useQuery } from "@tanstack/react-query";
import { pipelineApi } from "@/lib/api";
import { Play, RefreshCw } from "lucide-react";

export default function PipelinesPage() {
  const { data: runs, isLoading, refetch } = useQuery({
    queryKey: ["all-pipeline-runs"],
    queryFn: () => pipelineApi.getRuns({ limit: 50 }),
  });

  const handleTriggerPipeline = async (pipelineName: string) => {
    try {
      await pipelineApi.triggerPipeline({ pipeline_name: pipelineName });
      refetch();
    } catch (error) {
      console.error("Failed to trigger pipeline:", error);
    }
  };

  const pipelines = [
    { name: "daily_batch_pipeline", description: "Daily data processing" },
    { name: "trend_detection", description: "Trend intelligence pipeline" },
    { name: "emotion_analysis", description: "Emotion classification" },
    { name: "moderation_check", description: "Content moderation" },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Pipelines</h1>
          <p className="text-muted-foreground">
            Manage and monitor data pipelines
          </p>
        </div>
        <Button onClick={() => refetch()} variant="outline">
          <RefreshCw className="mr-2 h-4 w-4" />
          Refresh
        </Button>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {pipelines.map((pipeline) => (
          <Card key={pipeline.name}>
            <CardHeader>
              <CardTitle className="text-lg">{pipeline.name}</CardTitle>
              <p className="text-sm text-muted-foreground">
                {pipeline.description}
              </p>
            </CardHeader>
            <CardContent>
              <Button
                onClick={() => handleTriggerPipeline(pipeline.name)}
                className="w-full"
              >
                <Play className="mr-2 h-4 w-4" />
                Trigger Pipeline
              </Button>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Recent Runs</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="space-y-2">
              {[...Array(5)].map((_, i) => (
                <div key={i} className="h-16 animate-pulse rounded bg-muted" />
              ))}
            </div>
          ) : runs && runs.length > 0 ? (
            <div className="space-y-2">
              {runs.map((run) => (
                <div
                  key={run.run_id}
                  className="flex items-center justify-between rounded-lg border p-4"
                >
                  <div className="flex-1">
                    <p className="font-medium">{run.pipeline_name}</p>
                    <p className="text-sm text-muted-foreground">
                      Started: {new Date(run.start_time).toLocaleString()}
                    </p>
                    {run.end_time && (
                      <p className="text-sm text-muted-foreground">
                        Ended: {new Date(run.end_time).toLocaleString()}
                      </p>
                    )}
                  </div>
                  <div className="flex items-center gap-4">
                    {run.rows_in && (
                      <div className="text-sm">
                        <span className="text-muted-foreground">In:</span>{" "}
                        {run.rows_in.toLocaleString()}
                      </div>
                    )}
                    {run.rows_out && (
                      <div className="text-sm">
                        <span className="text-muted-foreground">Out:</span>{" "}
                        {run.rows_out.toLocaleString()}
                      </div>
                    )}
                    <span
                      className={`rounded-full px-3 py-1 text-xs font-medium ${
                        run.status === "success"
                          ? "bg-green-100 text-green-700"
                          : run.status === "failed"
                          ? "bg-red-100 text-red-700"
                          : "bg-blue-100 text-blue-700"
                      }`}
                    >
                      {run.status}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-center text-muted-foreground">
              No pipeline runs found
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
