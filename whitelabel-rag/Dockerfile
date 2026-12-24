# syntax=docker/dockerfile:1
# PocketProRoot Production Dockerfile
FROM python:3.11-slim

# Set metadata
LABEL maintainer="PocketProRoot"
LABEL description="PocketProRoot — Dee (DeoistHost) concierge"
LABEL version="1.0.0"

# Set working directory
WORKDIR /app

# Create non-root user for security
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Install system dependencies. BuildKit cache mounts keep the apt
# downloads between builds (even --fresh), so apt-get is not the
# 7-minute network wait it was in Deo's 2026-12-22 timeout photo.
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    curl \
    git \
    netcat-openbsd

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --prefer-binary -r requirements.txt

# Copy entrypoint script
# Strip any Windows CRLF line endings at build time: a CRLF shebang
# (#!/bin/bash\r) makes the container fail at start with
# "no such file or directory". .gitattributes forces LF on checkout,
# but this keeps the build working even from an already-CRLF checkout.
COPY docker-entrypoint.sh /usr/local/bin/
RUN sed -i 's/\r$//' /usr/local/bin/docker-entrypoint.sh \
    && chmod +x /usr/local/bin/docker-entrypoint.sh

# Cache-bust COPY by source hash (Deo live 2026-12-23 23:51):
# modified .dockerignore -> 741B context -> COPY app CACHED a
# poisoned corrupted layer. start.sh hashes app source; when it
# changes this LABEL layer changes and COPY below must re-run.

# Copy application code — explicit paths only, never COPY . .
# (2026-12-23: COPY . . + blacklist .dockerignore shipped a 1.63GB
# context from Deo's machine; whitelist .dockerignore + explicit
# COPY keeps the context to the app code, a few MB.)
COPY app ./app
COPY run.py ./

# Compile every Python file at build time: a syntax error (e.g. a
# locally corrupted merge, routes.py 2026-12-23) fails the build
# plainly naming the file, instead of the worker exiting at runtime
# after start claimed the stack was up.
# -f: force, never trust a .pyc (they are excluded by
# .dockerignore anyway; belt and braces after 2026-12-23).
# Compile gate restored 2026-12-24: without it a corrupted local
# routes.py built fine through a 24-minute --fresh, then the worker
# died at runtime. Failing the build names the file in seconds on a
# cached build; start.sh preflight catches it before building at all.
RUN python -m compileall -f -q app run.py

# Create necessary directories with proper permissions
RUN mkdir -p uploads chromadb_data data/root-admin \
    && chown -R appuser:appuser /app \
    && chmod -R 755 /app

# Set environment variables
ENV PYTHONPATH=/app
ENV FLASK_APP=run.py
ENV FLASK_ENV=production
ENV PYTHONUNBUFFERED=1
ENV WORKERS=1
ENV THREADS=4
ENV TIMEOUT=120
ENV KEEPALIVE=2

# Which git copy this image was built from. start.sh reads this
# label: if it matches the current copy and nothing is changed
# locally, --build skips rebuilding entirely (boot in seconds).
ARG GIT_SHA=unknown
LABEL org.opencontainers.image.revision=$GIT_SHA

# Expose port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1

# Switch to non-root user
USER appuser

# Set entrypoint (absolute path, no PATH lookup)
ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]

# Default command
CMD ["gunicorn"]