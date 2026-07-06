# --- Stage 1: Build dependencies ---
FROM python:3.11-slim AS builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Install dependencies into a wheelhouse/virtual env or direct directory
RUN pip install --no-cache-dir --user -r requirements.txt

# --- Stage 2: Final minimal image ---
FROM python:3.11-slim AS runner

WORKDIR /app

# Configure environment variables
ENV PYTHONUNBUFFERED=1 \
    PATH=/home/appuser/.local/bin:$PATH

# Create dedicated non-root user
RUN groupadd -g 1000 appgroup && \
    useradd -r -u 1000 -g appgroup -m -d /home/appuser appuser

# Copy dependencies installed in builder
COPY --from=builder /root/.local /home/appuser/.local

# Copy application source code
COPY --chown=appuser:appgroup main.py .

# Run as non-root user
USER appuser

# Liveness probe check script
HEALTHCHECK --interval=10s --timeout=5s --start-period=5s --retries=3 \
  CMD python -c "import os, datetime; st=os.stat('/tmp/healthcheck.txt').st_mtime; dt=datetime.datetime.now().timestamp() - st; exit(0 if dt < 20 else 1)"

CMD ["python", "main.py"]
