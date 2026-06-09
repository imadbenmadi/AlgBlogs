import { apiClient } from "./api-client";

export interface AnalyticsEventPayload {
    event_name: string;
    surface?: string;
    post_id?: string;
    topic_id?: string;
    comment_id?: string;
    position?: number;
    ranking_reason?: string;
    properties?: Record<string, any>;
}

// ---------------------------------------------------------------------------
// Queue + flush
// ---------------------------------------------------------------------------

const FLUSH_INTERVAL_MS = 5_000;
const MAX_BATCH_SIZE = 50;

let queue: AnalyticsEventPayload[] = [];
let flushTimer: ReturnType<typeof setTimeout> | null = null;

function scheduleFlush(): void {
    if (flushTimer !== null) return;
    flushTimer = setTimeout(() => {
        flushTimer = null;
        flush();
    }, FLUSH_INTERVAL_MS);
}

async function flush(): Promise<void> {
    if (queue.length === 0) return;
    const batch = queue.splice(0, MAX_BATCH_SIZE);
    try {
        await apiClient.post("/analytics/batch", batch);
    } catch {
        // non-blocking – drop the batch if the network is unavailable
    }
}

if (typeof window !== "undefined") {
    window.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "hidden") {
            flush();
        }
    });
}

// ---------------------------------------------------------------------------
// Session defaults
// ---------------------------------------------------------------------------

let sessionDefaults: Partial<AnalyticsEventPayload> = {};

export function initExperiments(surface: string): void {
    sessionDefaults = { surface };
}

// ---------------------------------------------------------------------------
// Public API
// ---------------------------------------------------------------------------

export function trackEvent(payload: AnalyticsEventPayload): void {
    if (typeof window === "undefined") return;

    queue.push({ ...sessionDefaults, ...payload });

    if (queue.length >= MAX_BATCH_SIZE) {
        if (flushTimer !== null) {
            clearTimeout(flushTimer);
            flushTimer = null;
        }
        flush();
    } else {
        scheduleFlush();
    }
}