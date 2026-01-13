/** @type {import('next').NextConfig} */
const nextConfig = {
    images: {
        domains: ["algblogs-lakehouse-prod.s3.amazonaws.com", "ui-avatars.com"],
    },
    env: {
        NEXT_PUBLIC_API_URL:
            process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000",
    },
};

module.exports = nextConfig;
