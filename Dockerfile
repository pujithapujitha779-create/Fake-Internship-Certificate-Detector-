FROM python:3.11-slim

# System dependencies: Tesseract OCR engine + Poppler (PDF support)
RUN apt-get update && apt-get install -y --no-install-recommends \
        tesseract-ocr poppler-utils libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn

COPY . .

ENV PORT=5000
EXPOSE 5000
CMD gunicorn --bind 0.0.0.0:${PORT} --timeout 120 app:app
