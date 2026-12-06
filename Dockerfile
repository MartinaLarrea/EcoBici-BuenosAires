ARG AIRFLOW_VERSION=3.4.0
FROM apache/airflow:${AIRFLOW_VERSION}
ARG AIRFLOW_VERSION

# Se instalan las librerías que usa el código con las versiones que Airflow
# publica como compatibles (constraints), para no romper la imagen.
RUN PY=$(python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')") \
    && pip install --no-cache-dir \
       --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-${PY}.txt" \
       pandas pyarrow requests python-dotenv sqlalchemy "psycopg[binary]"
