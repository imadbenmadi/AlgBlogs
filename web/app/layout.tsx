import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import Providers from "./providers";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

export const metadata: Metadata = {
  title: "AlgBlogs - Discover Local Stories Across Algeria",
  description: "Connect with your community, discover trending topics, and share stories from all 58 wilayas of Algeria.",
  keywords: ["Algeria", "blog", "community", "wilaya", "local news", "trending"],
  openGraph: {
    title: "AlgBlogs",
    description: "Discover local stories across Algeria",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={`${inter.variable} font-sans antialiased`}>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
