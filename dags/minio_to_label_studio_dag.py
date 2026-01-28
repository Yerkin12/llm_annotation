import os
from datetime import datetime
from airflow.models.dag import DAG
from airflow.operators.python import PythonOperator
from airflow.providers.amazon.hooks.s3 import S3Hook
from airflow.providers.postgres.hooks.postgres import PostgresHook
from label_studio_sdk import Client

# --- Connection and Configuration Variables ---
MINIO_CONN_ID = "minio_default"
POSTGRES_CONN_ID = "postgres_default"
LABEL_STUDIO_URL = os.environ.get("LABEL_STUDIO_URL", "http://label-studio:8080")
LABEL_STUDIO_API_KEY = os.environ.get("LABEL_STUDIO_API_KEY") # Store in Airflow Secrets
RAW_DATA_BUCKET = "raw-data"

# This should be the XML content of the label config.
# For this example, we'll just use a placeholder.
# In a real scenario, you would fetch this from a file or a variable.
with open('/opt/airflow/label-studio-templates/stt_verification.xml') as f:
    STT_LABEL_CONFIG = f.read()

def scan_minio_for_new_audio_files(**kwargs):
    """Scans MinIO for new audio files not yet in the database."""
    s3_hook = S3Hook(aws_conn_id=MINIO_CONN_ID)
    pg_hook = PostgresHook(postgres_conn_id=POSTGRES_CONN_ID)
    
    # This is a simplified scan; for production, consider a more robust
    # method like SQS notifications from MinIO events.
    # The prefix can be changed to scan other folders
    files = s3_hook.list_keys(bucket_name=RAW_DATA_BUCKET, prefix="finance/audio/", delimiter="/")
    
    if not files:
        print("No files found.")
        return []

    # Check which files already exist in the DB
    conn = pg_hook.get_conn()
    cursor = conn.cursor()
    cursor.execute("SELECT source_path FROM data_assets;")
    existing_files = {row[0] for row in cursor.fetchall()}
    cursor.close()
    conn.close()

    new_files = []
    for file_key in files:
        full_path = f"s3://{RAW_DATA_BUCKET}/{file_key}"
        if full_path not in existing_files:
            new_files.append(full_path)
            
    print(f"Found {len(new_files)} new files.")
    kwargs['ti'].xcom_push(key='new_files', value=new_files)

def register_new_files_in_postgres(**kwargs):
    """Registers new file paths into the PostgreSQL metadata database."""
    ti = kwargs['ti']
    new_files = ti.xcom_pull(key='new_files', task_ids='scan_for_new_files')

    if not new_files:
        print("No new files to register.")
        return

    pg_hook = PostgresHook(postgres_conn_id=POSTGRES_CONN_ID)
    rows = [
        (file_path, 'audio', 'finance', 'uploaded') for file_path in new_files
    ]
    
    pg_hook.insert_rows(
        table='data_assets',
        rows=rows,
        target_fields=['source_path', 'asset_type', 'sector', 'status'],
        commit_every=100,
        replace=False
    )
    print(f"Registered {len(rows)} new assets in PostgreSQL.")

def create_label_studio_tasks(**kwargs):
    """Creates a new project and tasks in Label Studio for the new files."""
    pg_hook = PostgresHook(postgres_conn_id=POSTGRES_CONN_ID)
    
    # Get all files awaiting labeling
    conn = pg_hook.get_conn()
    cursor = conn.cursor()
    cursor.execute("SELECT asset_id, source_path FROM data_assets WHERE status = 'uploaded';")
    files_to_label = cursor.fetchall()
    
    if not files_to_label:
        print("No files awaiting labeling.")
        cursor.close()
        conn.close()
        return

    ls = Client(url=LABEL_STUDIO_URL, api_key=LABEL_STUDIO_API_KEY)
    
    # Create one project per DAG run for simplicity
    project = ls.start_project(
        title=f"STT Verification - {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        label_config=STT_LABEL_CONFIG
    )
    
    tasks = []
    asset_ids_to_update = []
    for asset_id, source_path in files_to_label:
        # This URL path is how Label Studio accesses local files
        task_data = {"data": {"audio_url": f"/data/local-files/?d={source_path.replace('s3://', '')}"}}
        tasks.append(task_data)
        asset_ids_to_update.append(asset_id)

    # Import tasks to the project
    project.import_tasks(tasks)
    print(f"Created project {project.id} with {len(tasks)} tasks.")

    # Update status in PostgreSQL
    if asset_ids_to_update:
        # Create a string of placeholder for the IN clause
        placeholders = ','.join(['%s'] * len(asset_ids_to_update))
        sql = f"UPDATE data_assets SET status = 'labeling', label_studio_project_id = %s WHERE asset_id IN ({placeholders})"
        
        # Note: The project.id needs to be the first element in the tuple for parameters
        params = (project.id,) + tuple(asset_ids_to_update)
        cursor.execute(sql, params)
        conn.commit()
    
    cursor.close()
    conn.close()
    print(f"Updated status for {len(asset_ids_to_update)} assets to 'labeling'.")


with DAG(
    dag_id='minio_to_label_studio_pipeline',
    start_date=datetime(2026, 1, 1),
    schedule_interval='@hourly',
    catchup=False,
    tags=['data-labeling', 'mvp'],
) as dag:
    scan_task = PythonOperator(
        task_id='scan_for_new_files',
        python_callable=scan_minio_for_new_audio_files,
    )
    
    register_task = PythonOperator(
        task_id='register_files_in_postgres',
        python_callable=register_new_files_in_postgres,
    )
    
    labeling_task = PythonOperator(
        task_id='create_label_studio_tasks',
        python_callable=create_label_studio_tasks,
    )

    scan_task >> register_task >> labeling_task
