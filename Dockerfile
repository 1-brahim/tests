# Test runner image: Python + Selenium + headless Chromium/ChromeDriver
# (same python:3.12-slim base as the application image, so layers are shared)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CHROME_BIN=/usr/bin/chromium \
    CHROMEDRIVER_PATH=/usr/bin/chromedriver \
    HOME=/tmp

# Chromium and a matching ChromeDriver from the Debian repositories
RUN apt-get update \
 && apt-get install -y --no-install-recommends chromium chromium-driver fonts-liberation \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /tests
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pytest.ini .
COPY tests ./tests

# Results (JUnit XML + readable log) are written to /tests/results (mounted by Jenkins)
CMD ["bash", "-c", "mkdir -p results && set -o pipefail && pytest 2>&1 | tee results/pytest-output.txt"]
