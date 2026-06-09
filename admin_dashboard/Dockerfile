# Multi-stage build for the Next.js admin dashboard

FROM node:20-alpine AS deps
WORKDIR /app
COPY admin_dashboard/package.json admin_dashboard/package-lock.json ./
RUN npm ci

FROM node:20-alpine AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY admin_dashboard/ ./

ARG NEXT_PUBLIC_API_URL
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL}

RUN npm run build

FROM node:20-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production

COPY --from=builder /app/package.json ./package.json
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/public* ./public
COPY --from=builder /app/.next ./.next

EXPOSE 3001
CMD ["npm", "start"]
