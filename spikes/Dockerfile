# Phase 0 spike image: Python 3.13 + GDAL/GEOS/PROJ for GeoDjango + the Tailwind v4 standalone CLI.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends gdal-bin libgdal-dev libgeos-dev libproj-dev curl ca-certificates \
 && rm -rf /var/lib/apt/lists/*

# Tailwind CSS v4 standalone CLI (no Node), checked against the release's published checksums
ARG TAILWIND_VERSION=v4.3.5
RUN curl -sSfL -o /usr/local/bin/tailwindcss \
      https://github.com/tailwindlabs/tailwindcss/releases/download/${TAILWIND_VERSION}/tailwindcss-linux-x64 \
 && curl -sSfL -o /tmp/sha256sums.txt \
      https://github.com/tailwindlabs/tailwindcss/releases/download/${TAILWIND_VERSION}/sha256sums.txt \
 && cd /usr/local/bin && grep ' \./tailwindcss-linux-x64$\| tailwindcss-linux-x64$' /tmp/sha256sums.txt \
      | sed 's#\./tailwindcss-linux-x64#tailwindcss#; s#tailwindcss-linux-x64#tailwindcss#' | sha256sum -c - \
 && chmod +x /usr/local/bin/tailwindcss

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN tailwindcss -i static/css/input.css -o static/css/app.css --minify

RUN useradd --create-home spike && chown -R spike /app
USER spike

EXPOSE 8004
CMD ["uvicorn", "spike.asgi:application", "--host", "0.0.0.0", "--port", "8004"]
