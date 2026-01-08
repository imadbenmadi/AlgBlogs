import { prisma } from './prisma';
import { FeedOptions, FeedPost, FeedResponse } from '@/types/feed';

/**
 * Calculate user-specific score for a post
 */
export function calculateUserScore(
  post: any,
  user: { wilayaId?: number | null; interests: string[] }
): number {
  let score = 1.0;

  // Geo relevance - boost posts from same wilaya
  if (post.wilayaId && post.wilayaId === user.wilayaId) {
    score *= 1.5;
  }

  // Topic match - boost posts with matching interests
  if (user.interests.length > 0 && post.topicIds.length > 0) {
    const topicOverlap = post.topicIds.filter((topicId: string) =>
      user.interests.includes(topicId)
    ).length;
    score *= 1 + topicOverlap * 0.2;
  }

  // Freshness decay - exponential decay based on age
  const hoursOld = (Date.now() - new Date(post.createdAt).getTime()) / (1000 * 60 * 60);
  score *= Math.exp(-0.01 * hoursOld);

  // Engagement signals - logarithmic boost from upvotes
  score *= 1 + Math.log1p(post.upvoteCount) * 0.1;

  // View count factor
  score *= 1 + Math.log1p(post.viewCount) * 0.05;

  // Comment activity boost
  score *= 1 + Math.log1p(post.commentCount) * 0.15;

  return score;
}

/**
 * Get personalized feed for a user
 */
export async function getPersonalizedFeed(
  userId: string,
  options: FeedOptions
): Promise<FeedResponse> {
  const limit = options.limit || 20;
  const page = options.page || 1;
  const skip = (page - 1) * limit;

  // Get user profile
  const user = await prisma.user.findUnique({
    where: { id: userId },
    select: { wilayaId: true, interests: true },
  });

  if (!user) {
    throw new Error('User not found');
  }

  // Get recent posts (last 7 days for performance)
  const sevenDaysAgo = new Date();
  sevenDaysAgo.setDate(sevenDaysAgo.getDate() - 7);

  const posts = await prisma.post.findMany({
    where: {
      isPublished: true,
      createdAt: {
        gte: sevenDaysAgo,
      },
    },
    include: {
      author: {
        select: {
          id: true,
          username: true,
          displayName: true,
          avatarUrl: true,
        },
      },
    },
    orderBy: {
      createdAt: 'desc',
    },
    take: 200, // Get more posts to rank
  });

  // Calculate scores
  const scoredPosts = posts.map((post) => ({
    ...post,
    score: calculateUserScore(post, user),
  }));

  // Sort by score
  scoredPosts.sort((a, b) => b.score - a.score);

  // Paginate
  const paginatedPosts = scoredPosts.slice(skip, skip + limit);

  return {
    posts: paginatedPosts as FeedPost[],
    nextPage: paginatedPosts.length === limit ? page + 1 : null,
    hasMore: paginatedPosts.length === limit,
  };
}

/**
 * Get trending feed
 */
export async function getTrendingFeed(options: FeedOptions): Promise<FeedResponse> {
  const limit = options.limit || 20;
  const page = options.page || 1;
  const skip = (page - 1) * limit;

  // Get posts from last 24 hours
  const oneDayAgo = new Date();
  oneDayAgo.setDate(oneDayAgo.getDate() - 1);

  const whereClause: any = {
    isPublished: true,
    createdAt: {
      gte: oneDayAgo,
    },
  };

  if (options.wilayaId) {
    whereClause.wilayaId = options.wilayaId;
  }

  const posts = await prisma.post.findMany({
    where: whereClause,
    include: {
      author: {
        select: {
          id: true,
          username: true,
          displayName: true,
          avatarUrl: true,
        },
      },
    },
    take: limit,
    skip,
    orderBy: [
      { upvoteCount: 'desc' },
      { commentCount: 'desc' },
      { viewCount: 'desc' },
    ],
  });

  return {
    posts: posts as FeedPost[],
    nextPage: posts.length === limit ? page + 1 : null,
    hasMore: posts.length === limit,
  };
}

/**
 * Get explore feed - diverse content outside user's bubble
 */
export async function getExploreFeed(
  userId: string,
  options: FeedOptions
): Promise<FeedResponse> {
  const limit = options.limit || 20;
  const page = options.page || 1;
  const skip = (page - 1) * limit;

  // Get user profile
  const user = await prisma.user.findUnique({
    where: { id: userId },
    select: { wilayaId: true, interests: true },
  });

  // Get posts from different wilayas and topics
  const posts = await prisma.post.findMany({
    where: {
      isPublished: true,
      // Exclude user's wilaya if they have one
      ...(user?.wilayaId && {
        OR: [{ wilayaId: { not: user.wilayaId } }, { wilayaId: null }],
      }),
    },
    include: {
      author: {
        select: {
          id: true,
          username: true,
          displayName: true,
          avatarUrl: true,
        },
      },
    },
    take: limit,
    skip,
    orderBy: {
      createdAt: 'desc',
    },
  });

  return {
    posts: posts as FeedPost[],
    nextPage: posts.length === limit ? page + 1 : null,
    hasMore: posts.length === limit,
  };
}

/**
 * Get following feed - posts from followed users
 */
export async function getFollowingFeed(
  userId: string,
  options: FeedOptions
): Promise<FeedResponse> {
  const limit = options.limit || 20;
  const page = options.page || 1;
  const skip = (page - 1) * limit;

  // For now, return empty as we haven't implemented following yet
  // This would be extended when we add a Following model
  return {
    posts: [],
    nextPage: null,
    hasMore: false,
  };
}
