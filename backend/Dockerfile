# Stage 1: install the Python packages into a virtual environment.
FROM python:3.13-slim AS builder
COPY requirements.txt /tmp/requirements.txt
RUN python -m venv /venv \
    && /venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt \
    && /venv/bin/pip uninstall --yes pip

# Stage 2: the image we ship. It has no build leftovers, no root user and no
# pip: the running app does not need it, and Trivy found problems inside it.
FROM python:3.13-slim
ENV PATH="/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
RUN pip uninstall --yes pip \
    && useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin appuser
WORKDIR /app
COPY --from=builder /venv /venv
COPY app ./app
COPY init_db.py wsgi.py start.sh ./
USER 10001
EXPOSE 5000
HEALTHCHECK --interval=10s --timeout=3s --start-period=40s --retries=3 \
    CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:5000/health/ready', timeout=2)"]
CMD ["sh", "start.sh"]
