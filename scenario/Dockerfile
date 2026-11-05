FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY media_catalog/ ./media_catalog/
COPY samples/ ./samples/
CMD ["python", "-m", "media_catalog", "--input", "samples", "--output", "output"]
