ARG AIRFLOW_VERSION=3.4.0
FROM apache/airflow:${AIRFLOW_VERSION}
ARG AIRFLOW_VERSION

# Se instalan las librerías que usa el código con las versiones que Airflow
# publica como compatibles (constraints), para no romper la imagen.
RUN PY=$(python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')") \
    && pip install --no-cache-dir \
       --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-${PY}.txt" \
       pandas pyarrow requests python-dotenv sqlalchemy "psycopg[binary]"

# dbt en un entorno virtual aparte: sus dependencias no se mezclan con las de Airflow.
USER root
RUN python -m venv /opt/dbt_venv \
    && /opt/dbt_venv/bin/pip install --no-cache-dir "dbt-core==1.12.7" "dbt-postgres==1.11.0"
USER airflow

# Cosmos: convierte cada modelo de dbt en una tarea de Airflow. Se fija apache-airflow
# para que pip no lo actualice por accidente.
RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" "astronomer-cosmos==1.16.0"
