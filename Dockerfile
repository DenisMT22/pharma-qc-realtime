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

# Utilisateur non privilégié : l'API ne requiert aucun droit root à l'exécution.
RUN useradd --create-home --uid 10001 appuser

# Code applicatif (les artefacts modèle / index sont montés en volumes).
COPY api ./api
COPY ml ./ml
COPY rag ./rag
COPY ingestion ./ingestion

# Points de montage des volumes nommés : créés et attribués à `appuser` AVANT le
# montage. Docker initialise un volume nommé avec le contenu ET la propriété du
# répertoire de l'image ; sans ce chown, les volumes appartiendraient à root et
# l'API non privilégiée ne pourrait plus y écrire (index RAG, cache HF).
RUN mkdir -p /app/ml/artifacts /app/data/capa /app/rag/vectorstore /app/.hf_cache \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

# Le RAG vise Ollama sur l'hôte via host.docker.internal (voir docker-compose).
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
