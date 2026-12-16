# syntax=docker/dockerfile:1

# Build the React app with pnpm.
FROM node:24-slim AS frontend
RUN npm install --global pnpm@10
WORKDIR /app/frontend
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY frontend/ ./
RUN pnpm build

# Run FastAPI and serve the built app from the same origin.
FROM python:3.14-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
# Render terminates TLS in front of the container. Trust its forwarded headers
# so rate limiting and logs see the visitor's address instead of the proxy.
ENV FORWARDED_ALLOW_IPS=*
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ backend/
COPY --from=frontend /app/frontend/dist /app/static
WORKDIR /app/backend
ENV STATIC_DIR=/app/static
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
