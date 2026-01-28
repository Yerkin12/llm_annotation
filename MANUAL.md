# MVP Data Platform Setup Manual (V2)

This guide provides step-by-step instructions to set up, run, and configure the MVP Data Platform.

## 1. Credentials & Service URLs

| Service | URL | Username | Password |
| :--- | :--- | :--- | :--- |
| **Airflow** | `http://localhost:8080` | `admin` | `admin` |
| **Label Studio**| `http://localhost:8081` | *(User-created)* | *(User-created)* |
| **MinIO** | `http://localhost:9001` | `minioadmin` | `minioadmin` |
| **PostgreSQL**| `localhost:5432` | `airflow` | `airflow` |
| **Appsmith** | `http://localhost` | *(User-created)* | *(User-created)* |

---

## 2. Full Setup Guide

Follow these steps **in order**.

### Step 1: Start the Platform for the First Time

Run the following command in your terminal. This starts all services.
```bash
docker-compose up -d
```
**IMPORTANT:** Wait about 2-3 minutes for all services to initialize before proceeding.

### Step 2: Get Your Label Studio API Key

This key is required for Airflow to communicate with Label Studio.

1.  **Open Label Studio:** Navigate to `http://localhost:8081` in your browser.
2.  **Sign Up:** Create a new account. The very first account you create becomes the administrator.
3.  **Go to Account Settings:** After logging in, click the circular user icon in the top-right corner of the page and select **"Account & Settings"** from the dropdown menu.
4.  **Copy API Key:** On the account page, you will see a section titled **"Access Token"**. Your API key is the long string of characters listed there. Click the "Copy" button next to it.

### Step 3: Configure and Restart the Platform

1.  **Paste the API Key:** Open the `.env` file in your project folder. Paste the key you just copied, replacing the placeholder text `<REPLACE_WITH_YOUR_LABEL_STUDIO_API_KEY>`.
2.  **Restart Services:** This step is crucial for Airflow to load the new API key. Run the following command:
    ```bash
    docker-compose down && docker-compose up -d
    ```
    Again, wait 1-2 minutes for the services to come back online.

### Step 4: Configure MinIO

1.  **Open MinIO:** Navigate to `http://localhost:9001`.
2.  **Log In:** Use username `minioadmin` and password `minioadmin`.
3.  **Create Buckets:** Click the "Buckets" icon on the left menu and then "Create Bucket". Create the following four buckets:
    - `raw-data`
    - `labeled-data`
    - `training-ready`
    - `quarantine`

### Step 5: Configure Airflow

1.  **Open Airflow:** Navigate to `http://localhost:8080`.
2.  **Log In:** Use username `admin` and password `admin`.
3.  **Create MinIO Connection:**
    - Go to **Admin -> Connections**.
    - Click the `+` button to add a new record.
    - Set **Connection ID:** `minio_default`
    - Set **Connection Type:** `Amazon S3`
    - In the **"Extra"** field, paste the following JSON exactly: `{"endpoint_url": "http://minio:9000"}`
    - Set **AWS Access Key ID:** `minioadmin`
    - Set **AWS Secret Access Key:** `minioadmin`
    - Click **Save**.
4.  **Enable the DAG:** Go to the "DAGs" homepage and click the toggle next to `minio_to_label_studio_pipeline` to set it to "Active".

### Step 6: Configure Label Studio Storage Sync

This connects Label Studio to your MinIO buckets so it can find data to label and save the results.

1.  **Create a Project:** In Label Studio (`http://localhost:8081`), click "Create Project". Give it a name (e.g., "STT-Project"). You can select a template later.
2.  **Go to Settings:** Open the project and go to the "Settings" tab.
3.  **Cloud Storage:** Click on "Cloud Storage" in the left-side menu.
4.  **Add Source Storage:**
    - Click "Add Source Storage".
    - **Storage Type:** Select `Amazon S3`.
    - **Storage Title:** `MinIO Raw Data` (or any name).
    - **Bucket Name:** `raw-data`
    - **Bucket Prefix (Optional):** You can specify a folder, e.g., `finance/audio/`.
    - **AWS Access Key ID:** `minioadmin`
    - **AWS Secret Access Key:** `minioadmin`
    - **S3 Endpoint:** `http://minio:9000`
    - Toggle **"Treat every object as a source task"** to ON.
    - Click **"Add Storage"**.
5.  **Add Target Storage:**
    - Click "Add Target Storage".
    - **Storage Type:** Select `Amazon S3`.
    - **Storage Title:** `MinIO Labeled Data` (or any name).
    - **Bucket Name:** `labeled-data`
    - **AWS Access Key ID:** `minioadmin`
    - **AWS Secret Access Key:** `minioadmin`
    - **S3 Endpoint:** `http://minio:9000`
    - Click **"Add Storage"**.

Your platform is now fully configured.

---

## 4. Troubleshooting

**Issue: "localhost refused to connect"**
- **Reason:** Services are likely still starting. Wait 2-3 minutes after `docker-compose up -d`.
- **Action:** Check logs for errors: `docker-compose logs -f <service_name>` (e.g., `airflow-webserver`).