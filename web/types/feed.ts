export type FeedType = 'personalized' | 'trending' | 'following' | 'explore';

export interface FeedOptions {
  type: FeedType;
  page?: number;
  limit?: number;
  wilayaId?: number;
}

export interface FeedPost {
  id: string;
  title: string;
  excerpt?: string | null;
  coverImage?: string | null;
  authorId: string;
  wilayaId?: number | null;
  topicIds: string[];
  viewCount: number;
  upvoteCount: number;
  commentCount: number;
  createdAt: Date;
  score?: number;
  author: {
    id: string;
    username: string;
    displayName?: string | null;
    avatarUrl?: string | null;
  };
}

export interface FeedResponse {
  posts: FeedPost[];
  nextPage: number | null;
  hasMore: boolean;
}
