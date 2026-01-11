import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { Providers } from "@/components/providers/Providers";
import { Header } from "@/components/layout/Header";
import { Footer } from "@/components/layout/Footer";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
    metadataBase: new URL(
        process.env.NEXTAUTH_URL ||
            process.env.NEXT_PUBLIC_SITE_URL ||
            "http://localhost:3000"
    ),
    title: "AlgBlogs - Algerian Community Blogging Platform",
    description:
        "Discover trending topics, connect with your wilaya community, and share your stories on AlgBlogs - Algeria's premier blogging platform.",
    keywords: [
        "Algeria",
        "blogging",
        "community",
        "wilaya",
        "trends",
        "social",
    ],
    authors: [{ name: "AlgBlogs Team" }],
    openGraph: {
        title: "AlgBlogs - Algerian Community Platform",
        description: "Discover trending topics and connect with your community",
        url: "https://algblogs.com",
        siteName: "AlgBlogs",
        locale: "en_US",
        type: "website",
    },
    twitter: {
        card: "summary_large_image",
        title: "AlgBlogs",
        description: "Algerian Community Blogging Platform",
    },
    robots: {
        index: true,
        follow: true,
    },
};

export default function RootLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return (
        <html lang="en">
            <body className={inter.className}>
                <Providers>
                    <div className="flex flex-col min-h-screen">
                        <Header />
                        <main className="flex-1">{children}</main>
                        <Footer />
                    </div>
                </Providers>
            </body>
        </html>
    );
}
