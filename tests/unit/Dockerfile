FROM python:3.12-slim

WORKDIR /workspace

COPY services/frontend/requirements.txt /tmp/frontend.txt
COPY services/product/requirements.txt /tmp/product.txt
COPY services/order/requirements.txt /tmp/order.txt
COPY tests/unit/requirements.txt /tmp/testing.txt

RUN pip install --no-cache-dir \
    -r /tmp/frontend.txt \
    -r /tmp/product.txt \
    -r /tmp/order.txt \
    -r /tmp/testing.txt

COPY services/ services/
COPY tests/unit/ tests/unit/

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV COVERAGE_FILE=/tmp/.coverage

CMD ["pytest", "tests/unit", "-v", "--tb=short", "-p", "no:cacheprovider", "--junitxml=/reports/junit.xml", "--cov=services", "--cov-report=term-missing", "--cov-report=xml:/reports/coverage.xml"]
