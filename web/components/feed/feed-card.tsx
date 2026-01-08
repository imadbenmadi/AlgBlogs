"use client";

import Link from "next/link";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { ArrowUp, MessageCircle, Bookmark, Share2 } from "lucide-react";
import type { FeedResponse } from "../../../../shared/types";

interface FeedCardProps {
  post: FeedResponse;
}

export function FeedCard({ post }: FeedCardProps) {
  return (
    <Card className="hover:shadow-md transition-shadow">
      <CardHeader>
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <span className="font-medium">{post.wilaya_name}</span>
          <span>•</span>
          <span>{new Date(post.created_at).toLocaleDateString()}</span>
        </div>
      </CardHeader>
      <CardContent>
        <Link href={`/post/${post.post_id}`}>
          <h2 className="mb-2 text-xl font-semibold hover:text-primary">
            {post.title}
          </h2>
          <p className="mb-4 text-muted-foreground line-clamp-3">
            {post.body}
          </p>
        </Link>

        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button variant="ghost" size="sm" className="gap-2">
              <ArrowUp className="h-4 w-4" />
              <span className="text-sm">{Math.round(post.score)}</span>
            </Button>
            <Button variant="ghost" size="sm" className="gap-2">
              <MessageCircle className="h-4 w-4" />
              <span className="text-sm">Comments</span>
            </Button>
          </div>

          <div className="flex items-center gap-2">
            <Button variant="ghost" size="icon">
              <Bookmark className="h-4 w-4" />
            </Button>
            <Button variant="ghost" size="icon">
              <Share2 className="h-4 w-4" />
            </Button>
          </div>
        </div>

        {post.reason_codes && post.reason_codes.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-2">
            {post.reason_codes.map((code, index) => (
              <span
                key={index}
                className="rounded-full bg-primary/10 px-2 py-1 text-xs text-primary"
              >
                {code}
              </span>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
