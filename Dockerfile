
# Stage 1: Build frontend and backend
FROM node:24-bookworm-slim AS build

WORKDIR /app

COPY package.json package-lock.json ./
COPY backend/api/package.json ./backend/api/package.json
COPY frontend/web/package.json ./frontend/web/package.json

RUN npm ci

COPY . .

RUN npm run typecheck && npm run build


# Stage 2: Runtime
FROM node:24-bookworm-slim AS runtime

WORKDIR /app

ENV NODE_ENV=production
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
    python3 \
    python3-venv \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY package.json package-lock.json ./
COPY backend/api/package.json ./backend/api/package.json
COPY frontend/web/package.json ./frontend/web/package.json

RUN npm ci --omit=dev \
    && npm cache clean --force

COPY --from=build /app/backend/api/dist ./backend/api/dist
COPY --from=build /app/frontend/web/dist ./frontend/web/dist

COPY simulation-core ./simulation-core
COPY scripts/start-prod.mjs ./scripts/start-prod.mjs
COPY requirements.txt ./requirements.txt

RUN python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

ENV PATH="/opt/venv/bin:${PATH}"

EXPOSE 10000

CMD ["npm", "start"]
