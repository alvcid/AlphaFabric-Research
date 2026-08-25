FROM python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONHASHSEED=0 \
    UV_LINK_MODE=copy

RUN useradd --create-home --uid 10001 runner
WORKDIR /app
COPY pyproject.toml uv.lock README.md /app/
COPY src /app/src
COPY containers/runner.py /app/runner.py
COPY containers/security_probe.py /app/security_probe.py
RUN pip install --no-cache-dir uv==0.11.23 \
    && uv sync --frozen --no-dev \
    && rm -rf /root/.cache/pip /root/.cache/uv
USER runner
ENTRYPOINT ["/app/.venv/bin/python", "/app/runner.py"]
