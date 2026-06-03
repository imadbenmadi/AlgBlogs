/**
 * Persists feed/explore filter state in localStorage so navigating
 * away and back to the feed preserves the user's last selections.
 */

export interface FeedFilters {
    q?: string;
    wilaya_id?: number;
    topic_id?: string;
    sort?: "hot" | "new" | "top";
    time_window?: "hour" | "day" | "week" | "month" | "year" | "all";
}

const KEY = "algblogs_feed_filters";

export function loadFeedFilters(): FeedFilters {
    if (typeof window === "undefined") return {};
    try {
        const raw = localStorage.getItem(KEY);
        if (!raw) return {};
        return JSON.parse(raw) as FeedFilters;
    } catch {
        return {};
    }
}

export function saveFeedFilters(filters: FeedFilters): void {
    if (typeof window === "undefined") return;
    try {
        localStorage.setItem(KEY, JSON.stringify(filters));
    } catch {
        // quota exceeded – best effort
    }
}

export function clearFeedFilters(): void {
    if (typeof window === "undefined") return;
    try {
        localStorage.removeItem(KEY);
    } catch {
        // ignore
    }
}
