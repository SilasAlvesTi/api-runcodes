FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY api/integration-admin/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY api/integration-admin/ .
COPY nupreds_logohorizontal.svg static/nupreds-logo.svg
COPY logo-runcodes.svg static/runcodes-logo.svg

EXPOSE 8000

CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py ensure_dashboard_admin && python manage.py runserver 0.0.0.0:8000"]
