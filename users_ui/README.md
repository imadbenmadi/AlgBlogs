# AlgBlogs User Website

Modern Next.js 14 user-facing website for the AlgBlogs platform.

## Features

-   **Modern UI**: Clean, responsive design with Tailwind CSS
-   **SEO Optimized**: Server-side rendering, meta tags, Open Graph
-   **Authentication**: JWT-based auth with NextAuth.js
-   **Personalized Feed**: AI-powered recommendation engine
-   **Real-time Trends**: Live trending topics from all 58 wilayas
-   **Engagement Tracking**: Views, upvotes, comments, shares
-   **Geolocation**: Wilaya-aware content and filtering

## Tech Stack

-   Next.js 14 (App Router)
-   TypeScript
-   TailwindCSS
-   TanStack Query (React Query)
-   Framer Motion
-   date-fns
-   Lucide Icons
-   Zustand (state management)

## Installation

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build
npm start
```

## Environment Variables

This repo uses a single env file at the repo root. For local dev, set these in `../../.env` (or just run `../../run_all.ps1`, which loads it automatically):

```
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=your-secret-key
```

## Project Structure

```
src/
├── app/                    # Next.js App Router pages
│   ├── layout.tsx
│   ├── page.tsx           # Home + Feed
│   ├── posts/[id]/        # Post detail
│   ├── login/
│   ├── register/
│   └── profile/
├── components/
│   ├── layout/            # Header, Footer
│   ├── feed/              # Feed components
│   ├── trending/          # Trending sidebar
│   └── ui/                # Reusable UI components
├── lib/
│   ├── api.ts             # API client functions
│   └── api-client.ts      # Axios instance
└── types/
    └── index.ts           # TypeScript types
```

## API Integration

The website connects to the FastAPI backend at `NEXT_PUBLIC_API_URL`.

### Key Endpoints Used

-   `GET /feed` - Personalized user feed
-   `GET /trends` - Trending topics
-   `GET /posts/:id` - Post details
-   `POST /engagement/view` - Track post views
-   `POST /auth/register` - User registration
-   `POST /auth/login` - User login

## Features

### Feed Algorithm

The feed uses multi-factor ranking:

-   Trend score (from curated pipeline)
-   Geo-relevance (wilaya proximity)
-   Freshness (time decay)
-   Safety score (moderation flags)
-   User preferences (topic affinity)

### View Tracking

Posts automatically track views using Intersection Observer:

-   Triggers when 50% of post is visible
-   Tracked once per session
-   Sent asynchronously to API

### SEO

-   Dynamic meta tags per page
-   Open Graph tags for social sharing
-   JSON-LD structured data
-   Semantic HTML5

## Development

```bash
# Run linter
npm run lint

# Type check
npm run type-check
```

## Deployment

Deploy to Vercel:

```bash
vercel deploy
```

Or build manually:

```bash
npm run build
node .next/standalone/server.js
```
