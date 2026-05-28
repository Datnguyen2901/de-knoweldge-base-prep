"""
Customer Orders Pipeline
Schedule: @daily

Flow:
  S3 Sensor → Validate Schema → Databricks (Bronze→Silver) → dbt (Silver→Gold)

Error handling:
  - Schema validation writes bad records to S3 quarantine/
  - Auto Loader rescued_data_column captures schema drift
  - dbt tests (not_null, unique, accepted_values) block promotion to Gold
"""

from datetime import datetime, timedelta

from airflow.decorators import dag, task
from airflow.providers.amazon.aws.sensors.s3 import S3KeySensor
from airflow.providers.databricks.operators.databricks import DatabricksRunNowOperator
from airflow.providers.databricks.sensors.databricks import DatabricksRunNowSensor
from cosmos import DbtTaskGroup, ProjectConfig, ProfileConfig, ExecutionConfig
from cosmos.profiles.databricks import DatabricksTokenProfileMapping


# ── Config ──────────────────────────────────────────────────────
BUCKET          = "orders-data-lake"
LANDING_PREFIX  = "raw/orders/"
QUARANTINE_PREFIX = "quarantine/orders/"
DATABRICKS_JOB_ID = "12345"
DBT_PROJECT_PATH = "/opt/airflow/dbt/orders_project"


# ── DAG ─────────────────────────────────────────────────────────
@dag(
    schedule="@daily",
    start_date=datetime(2025, 1, 1),
    catchup=False,
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
    },
    tags=["orders", "databricks", "dbt"],
)
def customer_orders_pipeline():

    # ── Step 1: Wait for a new file ─────────────────────────────
    wait_for_file = S3KeySensor(
        task_id="wait_for_orders_file",
        bucket_key=f"s3://{BUCKET}/{LANDING_PREFIX}*",
        wildcard_match=True,
        poke_interval=60,
        timeout=60 * 60,  # 1 hour
        mode="reschedule",
    )

    # ── Step 2: Validate schema, quarantine bad records ─────────
    @task
    def validate_and_land():
        import json
        from pathlib import Path

        import boto3
        from pydantic import BaseModel, ValidationError

        s3 = boto3.client("s3")

        class OrderSchema(BaseModel):
            order_id: str
            customer_id: str
            product_id: str
            amount: float
            currency: str
            status: str
            created_at: str

        # List new files
        resp = s3.list_objects_v2(Bucket=BUCKET, Prefix=LANDING_PREFIX)
        files = [obj["Key"] for obj in resp.get("Contents", []) if obj["Key"].endswith(".json")]

        valid_count = 0
        quarantine_count = 0

        for file_key in files:
            obj = s3.get_object(Bucket=BUCKET, Key=file_key)
            raw = json.loads(obj["Body"].read())

            for record in raw:
                try:
                    OrderSchema(**record)
                except ValidationError:
                    # Write bad record to quarantine
                    quarantine_key = f"{QUARANTINE_PREFIX}{Path(file_key).name}"
                    s3.put_object(
                        Bucket=BUCKET,
                        Key=quarantine_key,
                        Body=json.dumps(record).encode(),
                    )
                    quarantine_count += 1
                    continue

                valid_count += 1

        print(f"Valid: {valid_count}, Quarantined: {quarantine_count}")

        # Trigger downstream only if there is valid data
        if valid_count == 0:
            raise ValueError("No valid records found — pipeline aborted")

    # ── Step 3: Trigger Databricks Auto Loader (Bronze → Silver) ─
    databricks_run = DatabricksRunNowOperator(
        task_id="run_bronze_to_silver",
        job_id=DATABRICKS_JOB_ID,
        notebook_params={
            "source_bucket": BUCKET,
            "landing_prefix": LANDING_PREFIX,
        },
    )

    databricks_sensor = DatabricksRunNowSensor(
        task_id="wait_for_bronze_to_silver",
        run_id=databricks_run.output,
        databricks_conn_id="databricks_default",
    )

    # ── Step 4: dbt — Silver → Gold ─────────────────────────────
    dbt_gold = DbtTaskGroup(
        group_id="dbt_gold",
        project_config=ProjectConfig(dbt_project_path=DBT_PROJECT_PATH),
        profile_config=ProfileConfig(
            profile_name="orders_project",
            target_name="prod",
            profile_mapping=DatabricksTokenProfileMapping(
                conn_id="databricks_default",
                profile_args={"schema": "gold"},
            ),
        ),
        execution_config=ExecutionConfig(
            dbt_executable_path="/opt/airflow/dbt_venv/bin/dbt"
        ),
        operator_args={
            "install_deps": True,
            "full_refresh": False,
        },
    )

    # ── Dependencies ────────────────────────────────────────────
    wait_for_file >> validate_and_land() >> databricks_run
    databricks_run >> databricks_sensor >> dbt_gold


customer_orders_pipeline()
