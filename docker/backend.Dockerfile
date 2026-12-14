# API and background worker: the same image, started with different commands.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HF_HOME=/models \
    TESSDATA_PREFIX=/usr/share/tesseract-ocr/5/tessdata

# Language data for reading scanned papers. Add tesseract-ocr-<lang> for other languages
# and set OCR_LANGUAGE.
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# The CPU build of torch is a tenth of the size of the default one.
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu

COPY backend/requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt \
    https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl

RUN useradd --create-home --uid 1000 app && mkdir /models && chown app:app /models
COPY backend/ .
USER app

EXPOSE 8000

# The API is only reachable through nginx, which passes on the address of the visitor.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers", "--forwarded-allow-ips", "*"]
