"use client";

import { useEffect, useMemo, useState } from "react";
import DOMPurify from "dompurify";

type TocItem = {
    id: string;
    text: string;
    level: number;
};

function hasHtmlTags(value: string): boolean {
    return /<\s*\w+[\s\S]*>/.test(value);
}

function escapeToHtml(text: string): string {
    const escaped = (text ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");
    return `<p>${escaped
        .replace(/\n\n+/g, "</p><p>")
        .replace(/\n/g, "<br />")}</p>`;
}

function slugify(input: string): string {
    const base = (input || "")
        .trim()
        .toLowerCase()
        .replace(/[^a-z0-9\s-]/g, "")
        .replace(/\s+/g, "-")
        .replace(/-+/g, "-")
        .replace(/^-|-$/g, "");
    return base || "section";
}

function buildProcessedHtmlAndToc(htmlOrText: string): {
    html: string;
    toc: TocItem[];
} {
    const raw = (htmlOrText ?? "").trim();
    const html = hasHtmlTags(raw) ? raw : escapeToHtml(raw);

    const sanitized = DOMPurify.sanitize(html, {
        USE_PROFILES: { html: true },
        ADD_ATTR: ["target", "rel"],
    });

    if (typeof window === "undefined") {
        return { html: sanitized, toc: [] };
    }

    const parser = new DOMParser();
    const doc = parser.parseFromString(sanitized, "text/html");

    const headings = Array.from(doc.querySelectorAll("h1, h2, h3"));
    const seenIds = new Set<string>();
    const toc: TocItem[] = [];

    for (const h of headings) {
        const text = (h.textContent || "").trim();
        if (!text) continue;

        let id = h.getAttribute("id") || slugify(text);
        let i = 2;
        while (seenIds.has(id)) {
            id = `${slugify(text)}-${i}`;
            i += 1;
        }
        seenIds.add(id);
        h.setAttribute("id", id);
        h.classList.add("scroll-mt-24");

        const level = Number(h.tagName.replace("H", ""));
        toc.push({ id, text, level });
    }

    // Ensure links are safe-ish.
    for (const a of Array.from(doc.querySelectorAll("a"))) {
        a.setAttribute("rel", "noopener noreferrer");
        if (!a.getAttribute("target")) a.setAttribute("target", "_blank");
    }

    // Make images block-level and stack nicely.
    for (const img of Array.from(doc.querySelectorAll("img"))) {
        img.classList.add("rounded-lg", "my-4");
        (img as any).loading = "lazy";
    }

    return { html: doc.body.innerHTML, toc };
}

export function ReadMode({ body, title }: { body: string; title?: string }) {
    const processed = useMemo(() => buildProcessedHtmlAndToc(body), [body]);
    const [activeId, setActiveId] = useState<string | null>(null);

    useEffect(() => {
        if (processed.toc.length === 0) return;

        const headings = processed.toc
            .map((t) => document.getElementById(t.id))
            .filter(Boolean) as HTMLElement[];

        if (headings.length === 0) return;

        const observer = new IntersectionObserver(
            (entries) => {
                const visible = entries
                    .filter((e) => e.isIntersecting)
                    .sort(
                        (a, b) =>
                            (a.boundingClientRect.top || 0) -
                            (b.boundingClientRect.top || 0)
                    );
                if (visible[0]?.target?.id) setActiveId(visible[0].target.id);
            },
            {
                root: null,
                rootMargin: "-20% 0px -70% 0px",
                threshold: [0, 1.0],
            }
        );

        for (const h of headings) observer.observe(h);
        return () => observer.disconnect();
    }, [processed.toc]);

    const onTocClick = (id: string) => {
        const el = document.getElementById(id);
        if (!el) return;
        el.scrollIntoView({ behavior: "smooth", block: "start" });
    };

    return (
        <div className="grid grid-cols-1 lg:grid-cols-[260px_1fr] gap-8">
            <aside className="hidden lg:block">
                <div className="sticky top-24 max-h-[calc(100vh-7rem)] overflow-auto rounded-xl border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 p-4">
                    <div className="text-sm font-semibold text-gray-900 dark:text-white mb-3">
                        {title ? "Contents" : "On this page"}
                    </div>
                    {processed.toc.length === 0 ? (
                        <div className="text-sm text-gray-600 dark:text-gray-400">
                            No headings yet.
                        </div>
                    ) : (
                        <nav className="space-y-1">
                            {processed.toc.map((t) => (
                                <button
                                    key={t.id}
                                    type="button"
                                    onClick={() => onTocClick(t.id)}
                                    className={`w-full text-left text-sm rounded px-2 py-1 hover:bg-gray-50 dark:hover:bg-gray-700 transition ${
                                        activeId === t.id
                                            ? "bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300"
                                            : "text-gray-700 dark:text-gray-300"
                                    }`}
                                    style={{
                                        paddingLeft:
                                            t.level === 1
                                                ? 8
                                                : t.level === 2
                                                ? 16
                                                : 24,
                                    }}
                                >
                                    {t.text}
                                </button>
                            ))}
                        </nav>
                    )}
                </div>
            </aside>

            <article className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
                <div
                    className="prose dark:prose-invert max-w-none"
                    dangerouslySetInnerHTML={{ __html: processed.html }}
                />
            </article>
        </div>
    );
}
