# Image Airflow exécutant le DAG pharma_qc_pipeline.
# Basée sur l'image officielle (Airflow + ses contraintes), à laquelle on ajoute
# les dépendances du pipeline (ingestion / dbt / ML / drift).
FROM apache/airflow:2.9.3-python3.11

COPY docker/requirements-pipeline.txt /tmp/requirements-pipeline.txt

# Installation sous les contraintes officielles d'Airflow 2.9.3 pour préserver
# l'environnement Airflow tout en ajoutant les libs du pipeline.
RUN pip install --no-cache-dir \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.9.3/constraints-3.11.txt" \
    -r /tmp/requirements-pipeline.txt
