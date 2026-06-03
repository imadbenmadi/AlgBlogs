/**
 * Lightweight HTML-to-plain-text converter used for generating post
 * excerpt previews without depending on a full DOM parser.
 */

export function htmlToPlainText(html: string): string {
    if (!html) return "";

    return html
        // Replace block-level elements with newlines
        .replace(/<\/(p|div|h[1-6]|li|br|blockquote|tr)>/gi, "\n")
        // Strip all remaining tags
        .replace(/<[^>]*>/g, "")
        // Decode common HTML entities
        .replace(/&amp;/g, "&")
        .replace(/&lt;/g, "<")
        .replace(/&gt;/g, ">")
        .replace(/&quot;/g, '"')
        .replace(/&#39;/g, "'")
        .replace(/&nbsp;/g, " ")
        // Collapse whitespace
        .replace(/[ \t]+/g, " ")
        .replace(/\n{3,}/g, "\n\n")
        .trim();
}
