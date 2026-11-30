# ── Frontend Dockerfile (nginx) ─────────────────────────────────────────────
FROM node:20-slim AS builder

WORKDIR /app
COPY package.json pnpm-lock.yaml* package-lock.json* ./
RUN npm install --frozen-lockfile 2>/dev/null || npm install
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
