from __future__ import annotations

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

from ingestion.pipeline import run as run_pipeline

DEFAULT_ARGS = {
    "owner": "aerorag",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": False,
}


def ingest_easa(**_: object) -> dict[str, int]:
    return run_pipeline(["easa"])


def ingest_faa(**_: object) -> dict[str, int]:
    return run_pipeline(["faa"])


with DAG(
    dag_id="aerorag_ingest",
    description="Daily ingestion of EASA and FAA regulatory documents into pgvector",
    schedule="@daily",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    default_args=DEFAULT_ARGS,
    tags=["aerorag", "ingestion"],
) as dag:
    easa_task = PythonOperator(
        task_id="ingest_easa",
        python_callable=ingest_easa,
    )

    faa_task = PythonOperator(
        task_id="ingest_faa",
        python_callable=ingest_faa,
    )

    easa_task >> faa_task
