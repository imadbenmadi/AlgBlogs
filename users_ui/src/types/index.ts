// Core API types
export interface User {
    id: string;
    email?: string | null;
    phone?: string | null;
    username: string;
    wilaya_id: number;
    created_at: string;
    avatar_url?: string;
    birth_year?: number | null;
    show_sensitive_content?: boolean;
}

export interface Post {
    post_id: string;
    user_id: string;
    title: string;
    body: string;
    created_at: string;
    wilaya_id: number;
    topic_id: string;
    language: string;
    author?: {
        username: string;
        avatar_url?: string;
    };
    metrics?: {
        views: number;
        upvotes: number;
        comments: number;
    };
    trend_score?: number;
    emotion_scores?: {
        anger: number;
        joy: number;
        fear: number;
        sadness: number;
        neutral: number;
    };
    moderation_decision?: string | null;
    is_sensitive?: boolean;
    should_blur?: boolean;
    sensitive_label?: string | null;
    is_locked?: boolean;
    is_saved?: boolean;
}

export interface FeedPost extends Post {
    feed_score: number;
    reason_codes: string[];
    ranking_reason?: string;
    score_components?: Record<string, number>;
    ranker_variant?: string;
    is_exploration?: boolean;
}

export interface TrendingTopic {
    topic_id: string;
    topic_name: string;
    trend_score: number;
    trend_type: "event" | "organic";
    post_count: number;
    wilaya_id?: number;
}

export interface Comment {
    comment_id: string;
    post_id: string;
    user_id: string;
    parent_comment_id?: string | null;
    body: string;
    created_at: string;
    author?: {
        username: string;
        avatar_url?: string;
    };
    upvotes?: number;
}

export interface EngagementEvent {
    event_type: "view" | "upvote" | "downvote" | "share" | "report";
    post_id: string;
    user_id: string;
    created_at: string;
    metadata?: Record<string, any>;
}

export interface ManualEvent {
    event_id: string;
    event_type: "football" | "politics" | "local";
    title: string;
    start_time: string;
    end_time: string;
    wilaya_id?: number;
    keywords: string[];
    priority: number;
}

export interface PaginatedResponse<T> {
    items: T[];
    total: number;
    page: number;
    page_size: number;
    has_more: boolean;
}

export const WILAYAS: Record<number, string> = {
    1: "Adrar",
    2: "Chlef",
    3: "Laghouat",
    4: "Oum El Bouaghi",
    5: "Batna",
    6: "Béjaïa",
    7: "Biskra",
    8: "Béchar",
    9: "Blida",
    10: "Bouira",
    11: "Tamanrasset",
    12: "Tébessa",
    13: "Tlemcen",
    14: "Tiaret",
    15: "Tizi Ouzou",
    16: "Algiers",
    17: "Djelfa",
    18: "Jijel",
    19: "Sétif",
    20: "Saïda",
    21: "Skikda",
    22: "Sidi Bel Abbès",
    23: "Annaba",
    24: "Guelma",
    25: "Constantine",
    26: "Médéa",
    27: "Mostaganem",
    28: "M'Sila",
    29: "Mascara",
    30: "Ouargla",
    31: "Oran",
    32: "El Bayadh",
    33: "Illizi",
    34: "Bordj Bou Arréridj",
    35: "Boumerdès",
    36: "El Tarf",
    37: "Tindouf",
    38: "Tissemsilt",
    39: "El Oued",
    40: "Khenchela",
    41: "Souk Ahras",
    42: "Tipaza",
    43: "Mila",
    44: "Aïn Defla",
    45: "Naâma",
    46: "Aïn Témouchent",
    47: "Ghardaïa",
    48: "Relizane",
    49: "Timimoun",
    50: "Bordj Badji Mokhtar",
    51: "Ouled Djellal",
    52: "Béni Abbès",
    53: "In Salah",
    54: "In Guezzam",
    55: "Touggourt",
    56: "Djanet",
    57: "El M'Ghair",
    58: "El Meniaa",
};
