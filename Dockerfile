# Official multi-platform CPython 3.12.16 / Debian bookworm image.
# Digest verified against Docker Hub metadata on 2026-12-04.
FROM python:3.12.16-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1

WORKDIR /app

# The project uses only the Python standard library: no apt/pip downloads.
COPY --chown=10001:10001 run.py pyproject.toml .python-version ./
COPY --chown=10001:10001 src/ ./src/
COPY --chown=10001:10001 tests/ ./tests/
COPY --chown=10001:10001 samples/ ./samples/

# Tests create temporary directories under /app, and the demo writes artifacts.
RUN python -c "import sys; assert sys.version_info[:3] == (3, 12, 16), sys.version" \
    && mkdir -p /app/artifacts \
    && chown 10001:10001 /app /app/artifacts

USER 10001:10001
ENTRYPOINT ["python", "/app/run.py"]
CMD ["verify", "--out", "/app/artifacts", "--iterations", "100"]
