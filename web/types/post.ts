export interface Post {
  id: string;
  title: string;
  body: string;
  excerpt?: string | null;
  coverImage?: string | null;
  authorId: string;
  wilayaId?: number | null;
  topicIds: string[];
  language?: string | null;
  viewCount: number;
  upvoteCount: number;
  commentCount: number;
  isPublished: boolean;
  createdAt: Date;
  updatedAt: Date;
  author?: {
    id: string;
    username: string;
    displayName?: string | null;
    avatarUrl?: string | null;
  };
}

export interface CreatePostInput {
  title: string;
  body: string;
  excerpt?: string;
  coverImage?: string;
  wilayaId?: number;
  topicIds: string[];
}

export interface UpdatePostInput {
  title?: string;
  body?: string;
  excerpt?: string;
  coverImage?: string;
  wilayaId?: number;
  topicIds?: string[];
}

export interface Comment {
  id: string;
  body: string;
  postId: string;
  authorId: string;
  parentId?: string | null;
  upvoteCount: number;
  createdAt: Date;
  updatedAt: Date;
  author?: {
    id: string;
    username: string;
    displayName?: string | null;
    avatarUrl?: string | null;
  };
  replies?: Comment[];
}

export interface CreateCommentInput {
  body: string;
  postId: string;
  parentId?: string;
}
