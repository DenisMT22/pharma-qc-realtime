# Image de l'API FastAPI (scoring d'anomalies /predict + RAG /ask).
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/.hf_cache

WORKDIR /app

# Dépendances d'abord (couche de cache stable).
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Code applicatif (les artefacts modèle / index sont montés en volumes).
COPY api ./api
COPY ml ./ml
COPY rag ./rag
COPY ingestion ./ingestion

EXPOSE 8000

# Le RAG vise Ollama sur l'hôte via host.docker.internal (voir docker-compose).
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
