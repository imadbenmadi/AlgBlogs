"use client";

import { useEffect } from "react";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import Underline from "@tiptap/extension-underline";
import Link from "@tiptap/extension-link";
import Image from "@tiptap/extension-image";

type RichTextEditorProps = {
    value: string;
    onChange: (html: string) => void;
    placeholder?: string;
    className?: string;
};

function hasHtmlTags(value: string): boolean {
    return /<\s*\w+[\s\S]*>/.test(value);
}

function normalizeToHtml(value: string): string {
    const v = (value ?? "").trim();
    if (!v) return "";
    if (hasHtmlTags(v)) return v;
    // Treat plain text as paragraphs with line breaks.
    const escaped = v
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");
    return `<p>${escaped
        .replace(/\n\n+/g, "</p><p>")
        .replace(/\n/g, "<br />")}</p>`;
}

export function RichTextEditor({
    value,
    onChange,
    placeholder,
    className,
}: RichTextEditorProps) {
    const editor = useEditor({
        immediatelyRender: false,
        extensions: [
            StarterKit.configure({
                heading: {
                    levels: [1, 2, 3, 4],
                },
            }),
            Underline,
            Link.configure({
                openOnClick: false,
                autolink: true,
                linkOnPaste: true,
            }),
            Image.configure({
                inline: false,
                allowBase64: true,
            }),
        ],
        content: normalizeToHtml(value),
        editorProps: {
            attributes: {
                class: "prose dark:prose-invert max-w-none focus:outline-none min-h-[220px] px-3 py-2",
            },
        },
        onUpdate: ({ editor }) => {
            onChange(editor.getHTML());
        },
    });

    // Keep editor content in sync if parent updates it.
    useEffect(() => {
        if (!editor) return;
        const next = normalizeToHtml(value);
        const current = editor.getHTML();
        if (next !== current) {
            editor.commands.setContent(next, { emitUpdate: false });
        }
    }, [value, editor]);

    if (!editor) return null;

    const btnBase =
        "px-2 py-1 rounded border border-gray-200 dark:border-gray-700 text-sm hover:bg-gray-50 dark:hover:bg-gray-700";

    const insertLink = () => {
        const prev = editor.getAttributes("link").href as string | undefined;
        const url =
            typeof window !== "undefined"
                ? window.prompt("Link URL", prev || "https://")
                : null;
        if (!url) return;
        editor
            .chain()
            .focus()
            .extendMarkRange("link")
            .setLink({ href: url })
            .run();
    };

    const insertImage = () => {
        const url =
            typeof window !== "undefined"
                ? window.prompt("Image URL (or paste a base64 data URL)")
                : null;
        if (!url) return;
        editor.chain().focus().setImage({ src: url }).run();
    };

    return (
        <div className={className}>
            <div className="flex flex-wrap gap-2 p-2 rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900">
                <button
                    type="button"
                    className={`${btnBase} ${
                        editor.isActive("bold")
                            ? "bg-gray-100 dark:bg-gray-700"
                            : ""
                    }`}
                    onClick={() => editor.chain().focus().toggleBold().run()}
                >
                    Bold
                </button>
                <button
                    type="button"
                    className={`${btnBase} ${
                        editor.isActive("italic")
                            ? "bg-gray-100 dark:bg-gray-700"
                            : ""
                    }`}
                    onClick={() => editor.chain().focus().toggleItalic().run()}
                >
                    Italic
                </button>
                <button
                    type="button"
                    className={`${btnBase} ${
                        editor.isActive("underline")
                            ? "bg-gray-100 dark:bg-gray-700"
                            : ""
                    }`}
                    onClick={() =>
                        editor.chain().focus().toggleUnderline().run()
                    }
                >
                    Underline
                </button>

                <span className="mx-1 w-px bg-gray-200 dark:bg-gray-700" />

                <button
                    type="button"
                    className={`${btnBase} ${
                        editor.isActive("heading", { level: 1 })
                            ? "bg-gray-100 dark:bg-gray-700"
                            : ""
                    }`}
                    onClick={() =>
                        editor.chain().focus().toggleHeading({ level: 1 }).run()
                    }
                >
                    H1
                </button>
                <button
                    type="button"
                    className={`${btnBase} ${
                        editor.isActive("heading", { level: 2 })
                            ? "bg-gray-100 dark:bg-gray-700"
                            : ""
                    }`}
                    onClick={() =>
                        editor.chain().focus().toggleHeading({ level: 2 }).run()
                    }
                >
                    H2
                </button>
                <button
                    type="button"
                    className={`${btnBase} ${
                        editor.isActive("heading", { level: 3 })
                            ? "bg-gray-100 dark:bg-gray-700"
                            : ""
                    }`}
                    onClick={() =>
                        editor.chain().focus().toggleHeading({ level: 3 }).run()
                    }
                >
                    H3
                </button>

                <span className="mx-1 w-px bg-gray-200 dark:bg-gray-700" />

                <button
                    type="button"
                    className={`${btnBase} ${
                        editor.isActive("bulletList")
                            ? "bg-gray-100 dark:bg-gray-700"
                            : ""
                    }`}
                    onClick={() =>
                        editor.chain().focus().toggleBulletList().run()
                    }
                >
                    • List
                </button>
                <button
                    type="button"
                    className={`${btnBase} ${
                        editor.isActive("orderedList")
                            ? "bg-gray-100 dark:bg-gray-700"
                            : ""
                    }`}
                    onClick={() =>
                        editor.chain().focus().toggleOrderedList().run()
                    }
                >
                    1. List
                </button>

                <span className="mx-1 w-px bg-gray-200 dark:bg-gray-700" />

                <button type="button" className={btnBase} onClick={insertLink}>
                    Link
                </button>
                <button
                    type="button"
                    className={btnBase}
                    onClick={() => editor.chain().focus().unsetLink().run()}
                    disabled={!editor.isActive("link")}
                >
                    Unlink
                </button>
                <button type="button" className={btnBase} onClick={insertImage}>
                    Image
                </button>

                <span className="mx-1 w-px bg-gray-200 dark:bg-gray-700" />

                <button
                    type="button"
                    className={btnBase}
                    onClick={() => editor.chain().focus().undo().run()}
                    disabled={!editor.can().undo()}
                >
                    Undo
                </button>
                <button
                    type="button"
                    className={btnBase}
                    onClick={() => editor.chain().focus().redo().run()}
                    disabled={!editor.can().redo()}
                >
                    Redo
                </button>
            </div>

            <div className="mt-2 rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900">
                <EditorContent editor={editor} />
            </div>

            {placeholder ? (
                <p className="mt-2 text-xs text-gray-500 dark:text-gray-400">
                    {placeholder}
                </p>
            ) : null}
        </div>
    );
}
