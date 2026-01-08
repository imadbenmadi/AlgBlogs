"use client";

import { useInfiniteQuery } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { FeedCard } from "./feed-card";
import { feedApi } from "@/lib/api";
import type { FeedResponse } from "../../../../shared/types";

interface FeedListProps {
  userId: string;
  wilayaId?: number;
}

export function FeedList({ userId, wilayaId }: FeedListProps) {
  const observerTarget = useRef<HTMLDivElement>(null);

  const { data, fetchNextPage, hasNextPage, isFetchingNextPage, isLoading } =
    useInfiniteQuery({
      queryKey: ["feed", userId, wilayaId],
      queryFn: ({ pageParam = 0 }) =>
        feedApi.getFeed({
          user_id: userId,
          wilaya_id: wilayaId,
          limit: 20,
          offset: pageParam,
        }),
      getNextPageParam: (lastPage, allPages) => {
        if (lastPage.length < 20) return undefined;
        return allPages.length * 20;
      },
      initialPageParam: 0,
    });

  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting && hasNextPage && !isFetchingNextPage) {
          fetchNextPage();
        }
      },
      { threshold: 0.1 }
    );

    const target = observerTarget.current;
    if (target) observer.observe(target);

    return () => {
      if (target) observer.unobserve(target);
    };
  }, [hasNextPage, isFetchingNextPage, fetchNextPage]);

  if (isLoading) {
    return (
      <div className="space-y-4">
        {[...Array(5)].map((_, i) => (
          <div key={i} className="h-48 animate-pulse rounded-lg bg-muted" />
        ))}
      </div>
    );
  }

  const posts = data?.pages.flatMap((page) => page) || [];

  return (
    <div className="space-y-4">
      {posts.map((post: FeedResponse) => (
        <FeedCard key={post.post_id} post={post} />
      ))}

      {hasNextPage && (
        <div ref={observerTarget} className="py-4 text-center">
          {isFetchingNextPage ? (
            <div className="animate-pulse">Loading more...</div>
          ) : (
            <div className="h-10" />
          )}
        </div>
      )}

      {!hasNextPage && posts.length > 0 && (
        <div className="py-4 text-center text-muted-foreground">
          You&apos;ve reached the end
        </div>
      )}

      {posts.length === 0 && (
        <div className="py-12 text-center text-muted-foreground">
          No posts found. Try adjusting your filters.
        </div>
      )}
    </div>
  );
}
