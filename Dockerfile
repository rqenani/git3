# Build frontend
FROM node:20-bullseye AS fe
WORKDIR /app/frontend
COPY frontend ./
# Work around npm optional deps bug with rollup platform packages
RUN npm ci --omit=optional || npm install --omit=optional --legacy-peer-deps
RUN npm run build

# Runtime
FROM python:3.12-slim
WORKDIR /app
ENV PIP_DISABLE_PIP_VERSION_CHECK=1
ENV PIP_NO_CACHE_DIR=1
ENV UVICORN_WORKERS=1
RUN python -m pip install -U pip
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --prefer-binary --no-cache-dir -r backend/requirements.txt
COPY backend ./backend
COPY --from=fe /app/frontend/dist/ ./backend/static/
EXPOSE 8000
CMD ["uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8000"]
