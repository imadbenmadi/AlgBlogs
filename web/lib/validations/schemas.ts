import { z } from 'zod';

export const loginSchema = z.object({
  email: z.string().email('Invalid email address'),
  password: z.string().min(6, 'Password must be at least 6 characters'),
});

export const registerSchema = z.object({
  email: z.string().email('Invalid email address'),
  username: z
    .string()
    .min(3, 'Username must be at least 3 characters')
    .max(30, 'Username must be less than 30 characters')
    .regex(/^[a-zA-Z0-9_-]+$/, 'Username can only contain letters, numbers, underscores, and hyphens'),
  password: z.string().min(6, 'Password must be at least 6 characters'),
  displayName: z.string().min(2, 'Display name must be at least 2 characters').optional(),
});

export const updateProfileSchema = z.object({
  displayName: z.string().min(2, 'Display name must be at least 2 characters').optional(),
  bio: z.string().max(500, 'Bio must be less than 500 characters').optional(),
  avatarUrl: z.string().url('Invalid URL').optional(),
  wilayaId: z.number().min(1).max(58).optional(),
  interests: z.array(z.string()).optional(),
});

export const createPostSchema = z.object({
  title: z.string().min(5, 'Title must be at least 5 characters').max(200, 'Title must be less than 200 characters'),
  body: z.string().min(20, 'Post body must be at least 20 characters'),
  excerpt: z.string().max(300, 'Excerpt must be less than 300 characters').optional(),
  coverImage: z.string().url('Invalid URL').optional(),
  wilayaId: z.number().min(1).max(58).optional(),
  topicIds: z.array(z.string()).min(1, 'At least one topic is required'),
});

export const updatePostSchema = z.object({
  title: z.string().min(5, 'Title must be at least 5 characters').max(200, 'Title must be less than 200 characters').optional(),
  body: z.string().min(20, 'Post body must be at least 20 characters').optional(),
  excerpt: z.string().max(300, 'Excerpt must be less than 300 characters').optional(),
  coverImage: z.string().url('Invalid URL').optional(),
  wilayaId: z.number().min(1).max(58).optional(),
  topicIds: z.array(z.string()).optional(),
});

export const createCommentSchema = z.object({
  body: z.string().min(1, 'Comment cannot be empty').max(1000, 'Comment must be less than 1000 characters'),
  postId: z.string(),
  parentId: z.string().optional(),
});

export const createManualEventSchema = z.object({
  eventType: z.enum(['football', 'politics', 'local', 'other']),
  title: z.string().min(5, 'Title must be at least 5 characters'),
  startTime: z.date(),
  endTime: z.date(),
  wilayaId: z.number().min(1).max(58).optional(),
  keywords: z.array(z.string()).min(1, 'At least one keyword is required'),
  priority: z.number().min(0).max(10).optional(),
});

export type LoginInput = z.infer<typeof loginSchema>;
export type RegisterInput = z.infer<typeof registerSchema>;
export type UpdateProfileInput = z.infer<typeof updateProfileSchema>;
export type CreatePostInput = z.infer<typeof createPostSchema>;
export type UpdatePostInput = z.infer<typeof updatePostSchema>;
export type CreateCommentInput = z.infer<typeof createCommentSchema>;
export type CreateManualEventInput = z.infer<typeof createManualEventSchema>;
