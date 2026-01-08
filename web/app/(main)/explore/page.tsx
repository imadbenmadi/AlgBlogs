"use client";

import { Card, CardContent } from "@/components/ui/card";
import { Compass, MapPin, Tag, TrendingUp } from "lucide-react";

export default function ExplorePage() {
  const categories = [
    { icon: TrendingUp, label: "Trending", href: "/trending" },
    { icon: MapPin, label: "Local Stories", href: "/local" },
    { icon: Tag, label: "Topics", href: "/topics" },
    { icon: Compass, label: "Discover", href: "/discover" },
  ];

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Explore</h1>
        <p className="text-muted-foreground">
          Discover new content from across Algeria
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {categories.map((category) => {
          const Icon = category.icon;
          return (
            <Card
              key={category.label}
              className="cursor-pointer hover:shadow-lg transition-shadow"
            >
              <CardContent className="flex flex-col items-center justify-center p-6 text-center">
                <Icon className="h-12 w-12 text-primary mb-4" />
                <h3 className="font-semibold text-lg">{category.label}</h3>
              </CardContent>
            </Card>
          );
        })}
      </div>

      <Card>
        <CardContent className="py-12 text-center">
          <h2 className="text-2xl font-bold mb-2">Coming Soon</h2>
          <p className="text-muted-foreground">
            More exploration features are on the way!
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
