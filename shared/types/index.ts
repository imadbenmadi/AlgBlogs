/**
 * Shared TypeScript types matching the AlgBlogs API schemas
 */

export interface FeedResponse {
  post_id: string;
  title: string;
  body: string;
  created_at: string;
  wilaya_name: string;
  score: number;
  reason_codes: string[];
}

export interface TrendResponse {
  topic_id: string;
  trend_score: number;
  trend_type: 'event' | 'organic';
  post_count: number;
  engagement_count: number;
  unique_users: number;
  wilaya_name: string | null;
}

export interface PipelineRunResponse {
  run_id: string;
  pipeline_name: string;
  start_time: string;
  end_time: string | null;
  status: 'running' | 'success' | 'failed';
  rows_in: number | null;
  rows_out: number | null;
  dq_passed: boolean | null;
}

export interface ModerationItem {
  content_type: 'post' | 'comment';
  content_id: string;
  toxicity_score: number;
  hate_score: number;
  violence_score: number;
  decision: string;
  created_at: string;
}

export interface ManualEventRequest {
  event_type: string;
  title: string;
  start_time: string;
  end_time?: string;
  wilaya_id?: number;
  keywords: string[];
  priority: number;
  created_by: string;
}

export interface ManualEventResponse extends ManualEventRequest {
  event_id: string;
  created_at: string;
  status: string;
}

export interface Wilaya {
  id: number;
  name: string;
  nameAr: string;
}

export interface User {
  id: string;
  username: string;
  email: string;
  wilaya_id?: number;
  avatar_url?: string;
  created_at: string;
}

export interface Post {
  post_id: string;
  user_id: string;
  title: string;
  body: string;
  created_at: string;
  wilaya_id: number;
  wilaya_name: string;
  topic_id?: string;
  tags?: string[];
  upvotes?: number;
  comments_count?: number;
}

export interface Comment {
  comment_id: string;
  post_id: string;
  user_id: string;
  body: string;
  created_at: string;
  upvotes?: number;
}

export interface EngagementEvent {
  event_id: string;
  event_type: 'view' | 'upvote' | 'downvote' | 'report' | 'comment' | 'share' | 'bookmark';
  post_id: string;
  user_id: string;
  created_at: string;
}
