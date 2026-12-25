FROM python:3.12-slim

WORKDIR /workspace

RUN apt-get update && apt-get install -y \
    --no-install-recommends \
    chromium \
    chromium-driver \
    fonts-liberation \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY tests/functional/requirements.txt /tmp/requirements.txt

RUN pip install --no-cache-dir -r /tmp/requirements.txt

COPY tests/functional/ tests/functional/

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV HOME=/tmp

CMD ["pytest", "tests/functional", "-v", "--tb=short", "-p", "no:cacheprovider", "--junitxml=/reports/junit.xml", "--html=/reports/report.html", "--self-contained-html"]
