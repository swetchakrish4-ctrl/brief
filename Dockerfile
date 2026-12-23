# ---------------------------------------------------------------------------
# BriefReady — single-image full-stack deployment
# Builds the React frontend, installs Python deps, and serves both from
# uvicorn on port 7860 (Hugging Face Spaces Docker SDK default).
# ---------------------------------------------------------------------------

# --- Stage 1: build the React frontend ----------------------------------
FROM node:24-slim AS frontend-build

WORKDIR /app/frontend

# The build context root contains a frontend/ folder; copy its contents
# into the container's /app/frontend working directory.
COPY frontend/package.json frontend/package-lock.json* ./
COPY frontend/vite.config.* frontend/index.html ./
COPY frontend/src ./src

RUN npm install --no-audit && npm run build

# --- Stage 2: Python runtime with backend + built frontend -------------
FROM python:3.14-slim AS runtime

# Install Python dependencies first (before copying code, for better layer caching).
COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

WORKDIR /app/backend

# Copy backend code (provides the app/ package at /app/backend/app/).
COPY backend/ ./

# Copy the built frontend static files from the frontend-build stage.
# Placed at /app/frontend/dist, two levels above the backend app/ package.
COPY --from=frontend-build /app/frontend/dist /app/frontend/dist

# Frontend env: empty means relative paths (same-origin with FastAPI).
ENV VITE_API_BASE_URL=""

# Backend env (set at deploy time via Hugging Face Secrets / env vars).
ENV AI_PROVIDER=openai
ENV AI_API_KEY=""
ENV AI_MODEL=""
ENV AI_BASE_URL=""
ENV AI_TIMEOUT_SECONDS=45
ENV AI_MAX_OUTPUT_TOKENS=4096
ENV AI_ALLOW_DEV_FALLBACK=false
ENV CORS_ORIGINS="*"
ENV MIN_REQUEST_CHARS=10
ENV MAX_REQUEST_CHARS=10000

EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '7860') + '/api/health')" || exit 1

# Start the FastAPI app from the backend/ folder. The `app` package lives
# at backend/app/, and frontend/dist sits alongside backend/.
# Render sets PORT at runtime. The shell form lets ${PORT:-7860} expand.
CMD ["sh", "-c", "python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
