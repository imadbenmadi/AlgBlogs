"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useQuery } from "@tanstack/react-query";
import { pipelineApi } from "@/lib/api";
import { Activity, Database, AlertTriangle, CheckCircle } from "lucide-react";

export default function DashboardPage() {
  const { data: recentRuns } = useQuery({
    queryKey: ["pipeline-runs"],
    queryFn: () => pipelineApi.getRuns({ limit: 5 }),
  });

  const stats = [
    {
      title: "Total Users",
      value: "12,543",
      icon: Activity,
      trend: "+12% from last month",
    },
    {
      title: "Posts Today",
      value: "1,234",
      icon: Database,
      trend: "+5% from yesterday",
    },
    {
      title: "Active Pipelines",
      value: "8",
      icon: CheckCircle,
      trend: "All running",
    },
    {
      title: "Moderation Queue",
      value: "42",
      icon: AlertTriangle,
      trend: "Needs review",
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground">
          Overview of your AlgBlogs platform
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <Card key={stat.title}>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">
                  {stat.title}
                </CardTitle>
                <Icon className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{stat.value}</div>
                <p className="text-xs text-muted-foreground">{stat.trend}</p>
              </CardContent>
            </Card>
          );
        })}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Recent Pipeline Runs</CardTitle>
        </CardHeader>
        <CardContent>
          {recentRuns && recentRuns.length > 0 ? (
            <div className="space-y-2">
              {recentRuns.map((run) => (
                <div
                  key={run.run_id}
                  className="flex items-center justify-between rounded-lg border p-3"
                >
                  <div>
                    <p className="font-medium">{run.pipeline_name}</p>
                    <p className="text-sm text-muted-foreground">
                      {new Date(run.start_time).toLocaleString()}
                    </p>
                  </div>
                  <span
                    className={`rounded-full px-2 py-1 text-xs font-medium ${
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
              ))}
            </div>
          ) : (
            <p className="text-muted-foreground">No recent pipeline runs</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
