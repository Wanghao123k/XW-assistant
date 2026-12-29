FROM node:24-bookworm-slim AS frontend-build

WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8000

WORKDIR /app

# Versions match uv.lock; RAG/training dependencies are not part of this image.
RUN pip install --no-cache-dir --index-url https://pypi.tuna.tsinghua.edu.cn/simple/ \
    alembic==1.20.1 \
    fastapi==0.141.1 \
    langchain-core==1.9.2 \
    langchain-openai==1.1.9 \
    langgraph==1.3.0 \
    openai==1.109.1 \
    'psycopg[binary]==3.3.9' \
    'pwdlib[argon2]==0.4.2' \
    pydantic==2.11.10 \
    python-dotenv==1.2.3 \
    redis==8.2.0 \
    sqlalchemy==2.0.52 \
    uvicorn==0.52.4 \
    && groupadd --system app \
    && useradd --system --gid app --home-dir /app app

COPY backend/ ./backend/
COPY alembic.ini ./alembic.ini
COPY migrations/ ./migrations/
COPY --from=frontend-build /frontend/dist/ ./frontend/dist/
COPY frontend/yearly-scrapbook-2026/ ./frontend/yearly-scrapbook-2026/

USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ['PORT'] + '/healthz', timeout=3).close()"

CMD ["python", "-m", "backend.main"]
