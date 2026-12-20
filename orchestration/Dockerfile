# Airflow with the pipeline's libraries, plus dbt in an environment of its own.
# Python 3.10, the same as local development and CI, so the tasks run what the tests ran.
FROM apache/airflow:3.3.2-python3.10

# The pipeline's pins, identical to requirements-dev.txt (tests/test_versions.py checks it).
# Naming apache-airflow in the same command stops pip from upgrading or downgrading it.
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" -r /tmp/requirements.txt

# dbt's dependencies clash with Airflow's, and a separate environment lets either be
# upgraded without breaking the other. /opt belongs to root, so root creates the folder
# and hands it to the airflow user, who installs into it.
USER root
RUN mkdir /opt/dbt-venv && chown airflow:0 /opt/dbt-venv
USER airflow
RUN python -m venv /opt/dbt-venv \
 && /opt/dbt-venv/bin/pip install --no-cache-dir dbt-core==1.11.17 dbt-postgres==1.11.0
