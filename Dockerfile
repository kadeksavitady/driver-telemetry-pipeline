FROM apache/airflow:3.4.1-python3.12

USER airflow

COPY requirements-docker.txt /tmp/requirements-docker.txt

RUN pip install --no-cache-dir \
    "apache-airflow==3.4.1" \
    "apache-airflow-providers-standard==1.22.1" \
    -r /tmp/requirements-docker.txt
