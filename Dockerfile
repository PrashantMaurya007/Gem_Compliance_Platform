FROM python:3.11-slim

WORKDIR /srv/app

# System deps for PyMuPDF's rendering libs
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY mock_portal_data ./mock_portal_data
COPY static ./static

# .env is intentionally NOT copied — pass config via environment variables
# or a runtime-mounted volume instead (see docker-compose.yml).

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
