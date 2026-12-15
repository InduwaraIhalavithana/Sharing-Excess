# syntax=docker/dockerfile:1.7
# Sharing Excess v3. Targets: "dev" (code mounted, dev tools, live reload) and "prod" (default; baked code, no dev tools).

# ---------- Tailwind CSS v4 standalone CLI (no Node), checksum-verified ----------
FROM debian:trixie-slim AS tailwind
ARG TAILWIND_VERSION=v4.3.5
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates && rm -rf /var/lib/apt/lists/*
RUN curl -sSfL -o /usr/local/bin/tailwindcss \
      https://github.com/tailwindlabs/tailwindcss/releases/download/${TAILWIND_VERSION}/tailwindcss-linux-x64 \
 && curl -sSfL -o /tmp/sha256sums.txt \
      https://github.com/tailwindlabs/tailwindcss/releases/download/${TAILWIND_VERSION}/sha256sums.txt \
 && cd /usr/local/bin \
 && grep -E '(\./)?tailwindcss-linux-x64$' /tmp/sha256sums.txt | sed -E 's#(\./)?tailwindcss-linux-x64#tailwindcss#' | sha256sum -c - \
 && chmod +x /usr/local/bin/tailwindcss

# ---------- Python base: GeoDjango libraries + uv ----------
FROM python:3.13-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy \
    PATH="/opt/venv/bin:$PATH"
RUN apt-get update \
 && apt-get install -y --no-install-recommends gdal-bin libgdal-dev libgeos-dev libproj-dev gettext \
 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.13.9 /uv /usr/local/bin/uv
WORKDIR /app

# ---------- Development: all groups, Tailwind CLI for the watcher, code mounted at /app ----------
FROM base AS dev
COPY --from=tailwind /usr/local/bin/tailwindcss /usr/local/bin/tailwindcss
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --all-groups
ENV DJANGO_SETTINGS_MODULE=config.settings.dev WATCHFILES_FORCE_POLLING=true
EXPOSE 8004
CMD ["sh", "-c", "python manage.py migrate --noinput && uvicorn config.asgi:application --host 0.0.0.0 --port 8004 --reload --reload-dir apps --reload-dir config --reload-dir templates --reload-dir locale --reload-include '*.html' --reload-include '*.mo'"]

# ---------- CSS build for production ----------
FROM tailwind AS css
WORKDIR /app
COPY static ./static
COPY templates ./templates
COPY apps ./apps
RUN tailwindcss -i static/src/app.css -o static/css/app.css --minify

# ---------- Production ----------
FROM base AS prod
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev
COPY . .
COPY --from=css /app/static/css/app.css ./static/css/app.css
# The Tailwind source is only for the css stage; collectstatic's manifest can't resolve its @import.
RUN rm -rf static/src
ENV DJANGO_SETTINGS_MODULE=config.settings.prod
RUN export SECRET_KEY=build-only-not-secret-0123456789abcdef0123456789-xyz DATABASE_URL=postgis://x:x@localhost/x \
 && python manage.py collectstatic --noinput && python manage.py compilemessages -v0 \
 && useradd --create-home app && mkdir -p media private && chown -R app /app
USER app
EXPOSE 8004
# Pages: gunicorn (WSGI, processes x threads). The WebSocket service runs the same image with the ASGI command:
#   uvicorn config.asgi:application --host 0.0.0.0 --port 8004 --proxy-headers --forwarded-allow-ips "*"
CMD ["gunicorn", "config.wsgi:application", "--config", "deploy/gunicorn.conf.py"]

# ---------- nginx with the collected static files (production front end) ----------
FROM nginx:1.28-alpine AS proxy
COPY deploy/nginx/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=prod /app/staticfiles /srv/static

# ---------- the same, with a self-signed certificate, for local measurements only ----------
FROM proxy AS proxy-local
RUN apk add --no-cache openssl && mkdir -p /etc/nginx/certs \
 && openssl req -x509 -nodes -newkey rsa:2048 -days 30 -subj "/CN=proxy" -addext "subjectAltName=DNS:proxy,DNS:localhost" \
    -keyout /etc/nginx/certs/privkey.pem -out /etc/nginx/certs/fullchain.pem 2>/dev/null
