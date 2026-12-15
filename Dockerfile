# ==========================================
# Stage 1: Build dependencies
# ==========================================

FROM python:3.14.7-slim AS builder

WORKDIR /build

# Create a Linux virtual environment
RUN python -m venv /opt/venv

ENV PATH="/opt/venv/bin:$PATH"

# Upgrade pip to address bundled certifi vulnerability
RUN python -m pip install --no-cache-dir --upgrade pip==26.3.1

# Install production dependencies only
COPY requirements.txt .

RUN python -m pip install \
    --no-cache-dir \
    --index-url https://pypi.org/simple/ \
    --timeout 120 \
    --retries 5 \
    -r requirements.txt


# ==========================================
# Stage 2: Production runtime
# ==========================================

FROM python:3.14.7-slim AS runtime

# Upgrade pip in the base runtime environment
RUN python -m pip install --no-cache-dir --upgrade pip==26.3.1

# Configure Python and the application
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    APP_HOST=0.0.0.0 \
    APP_PORT=8080

WORKDIR /app

# Create a non-root application user
RUN groupadd --gid 10001 appgroup && \
    useradd --uid 10001 \
            --gid appgroup \
            --no-create-home \
            --shell /usr/sbin/nologin \
            appuser

# Copy dependencies from the builder stage
COPY --from=builder /opt/venv /opt/venv

# Copy application source code
COPY --chown=10001:10001 app/ ./app/

# Run as a non-root user
USER 10001:10001

# Expose the application port
EXPOSE 8080

# Start CharacterForge using Waitress
CMD ["python", "-m", "app.server"]
