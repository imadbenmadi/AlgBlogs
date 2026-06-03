import { apiClient } from "./api-client";
import type {
    User,
    Post,
    FeedPost,
    TrendingTopic,
    Comment,
    ManualEvent,
    PaginatedResponse,
} from "@/types";

// Authentication
export const authApi = {
    register: async (data: {
        identifier: string;
        username: string;
        password: string;
        wilaya_id: number;
    }) => {
        const identifier = data.identifier.trim();
        const isEmail = identifier.includes("@");
        const response = await apiClient.post<{ user: User; token: string }>(
            "/auth/register",
            {
                email: isEmail ? identifier : undefined,
                phone: !isEmail ? identifier : undefined,
                username: data.username,
                password: data.password,
                wilaya_id: data.wilaya_id,
            }
        );
        return response.data;
    },

    login: async (credentials: { identifier: string; password: string }) => {
        const identifier = credentials.identifier.trim();
        const isEmail = identifier.includes("@");
        const response = await apiClient.post<{ user: User; token: string }>(
            "/auth/login",
            {
                email: isEmail ? identifier : undefined,
                phone: !isEmail ? identifier : undefined,
                password: credentials.password,
            }
        );
        return response.data;
    },

    me: async () => {
        const response = await apiClient.get<User>("/auth/me");
        return response.data;
    },

    updateMe: async (data: {
        username?: string | null;
        email?: string | null;
        phone?: string | null;
        wilaya_id?: number | null;
        birth_year?: number | null;
        show_sensitive_content?: boolean;
    }) => {
        const response = await apiClient.patch<User>("/users/me", data);
        return response.data;
    },

    changePassword: async (data: {
        current_password: string;
        new_password: string;
    }) => {
        const response = await apiClient.post("/users/me/change-password", data);
        return response.data;
    },
};

// Feed API
export const feedApi = {
    getFeed: async (params: {
        page?: number;
        page_size?: number;
        q?: string;
        wilaya_id?: number;
        topic_id?: string;
        sort?: "hot" | "new" | "top";
        time_window?: "hour" | "day" | "week" | "month" | "year" | "all";
        user_id?: string;
    }) => {
        const response = await apiClient.get<PaginatedResponse<FeedPost>>(
            "/feed",
            { params }
        );
        return response.data;
    },
};

// Posts API
export const postsApi = {
    getPost: async (postId: string) => {
        const response = await apiClient.get<Post>(`/posts/${postId}`);
        return response.data;
    },

    createPost: async (data: {
        title: string;
        body: string;
        topic_id: string;
        language: string;
    }) => {
        const response = await apiClient.post<Post>("/posts", data);
        return response.data;
    },

    getComments: async (postId: string, params?: { sort?: "best" | "new" }) => {
        const response = await apiClient.get<Comment[]>(
            `/posts/${postId}/comments`,
            { params }
        );
        return response.data;
    },

    addComment: async (postId: string, body: string, parentCommentId?: string | null) => {
        const response = await apiClient.post<Comment>(
            `/posts/${postId}/comments`,
            { body, parent_comment_id: parentCommentId ?? null }
        );
        return response.data;
    },

    savePost: async (postId: string) => {
        await apiClient.post(`/posts/${postId}/save`);
    },

    unsavePost: async (postId: string) => {
        await apiClient.delete(`/posts/${postId}/save`);
    },

    getSavedPosts: async (params?: { page?: number; page_size?: number }) => {
        const response = await apiClient.get<PaginatedResponse<FeedPost>>(
            "/users/me/saved",
            { params }
        );
        return response.data;
    },
};

// Trends API
export const trendsApi = {
    getTrending: async (params: { wilaya_id?: number; limit?: number }) => {
        const response = await apiClient.get<TrendingTopic[]>("/trends", {
            params,
        });
        return response.data;
    },
};

// Engagement API
export const engagementApi = {
    trackView: async (postId: string) => {
        await apiClient.post("/engagement/view", { post_id: postId });
    },

    upvote: async (postId: string) => {
        await apiClient.post("/engagement/upvote", { post_id: postId });
    },

    downvote: async (postId: string) => {
        await apiClient.post("/engagement/downvote", { post_id: postId });
    },

    commentUpvote: async (commentId: string) => {
        await apiClient.post("/engagement/comment-upvote", { comment_id: commentId });
    },

    commentDownvote: async (commentId: string) => {
        await apiClient.post("/engagement/comment-downvote", { comment_id: commentId });
    },

    report: async (postId: string, reason: string) => {
        await apiClient.post("/engagement/report", { post_id: postId, reason });
    },
};

// Subscriptions API
export const subscriptionsApi = {
    list: async () => {
        const response = await apiClient.get<PaginatedResponse<TrendingTopic>>(
            "/users/me/subscriptions"
        );
        return response.data;
    },

    follow: async (topicId: string) => {
        const response = await apiClient.post(
            `/users/me/subscriptions/${encodeURIComponent(topicId)}`
        );
        return response.data;
    },

    unfollow: async (topicId: string) => {
        const response = await apiClient.delete(
            `/users/me/subscriptions/${encodeURIComponent(topicId)}`
        );
        return response.data;
    },
};

// Admin API
export const adminApi = {
    // Manual Events
    getManualEvents: async () => {
        const response = await apiClient.get<ManualEvent[]>("/admin/events");
        return response.data;
    },

    createManualEvent: async (data: Omit<ManualEvent, "event_id">) => {
        const response = await apiClient.post<ManualEvent>(
            "/admin/events",
            data
        );
        return response.data;
    },

    deleteManualEvent: async (eventId: string) => {
        await apiClient.delete(`/admin/events/${eventId}`);
    },

    // Pipeline Management
    triggerPipeline: async (
        pipelineName: string,
        params?: Record<string, any>
    ) => {
        const response = await apiClient.post("/admin/pipelines/trigger", {
            pipeline_name: pipelineName,
            params,
        });
        return response.data;
    },

    getPipelineRuns: async (limit?: number) => {
        const response = await apiClient.get("/admin/pipelines/runs", {
            params: { limit },
        });
        return response.data;
    },

    // Data Seeding
    seedData: async (config: {
        users: number;
        posts_per_user: number;
        comments_per_post: number;
    }) => {
        const response = await apiClient.post("/admin/seed", config);
        return response.data;
    },
};
