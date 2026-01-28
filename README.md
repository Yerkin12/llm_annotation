# LLM Annotation Platform

This project provides a complete, containerized platform for data annotation, specifically designed for building and managing datasets for Large Language Models (LLMs). It integrates several open-source tools to provide a seamless workflow for data ingestion, labeling, and storage.

## Core Components

*   **[Airflow](https://airflow.apache.org/)**: Orchestrates the data pipelines, moving data from raw storage to the labeling interface.
*   **[Label Studio](https://labelstud.io/)**: A flexible data labeling tool for a wide variety of data types, including text, audio, and images.
*   **[MinIO](https://min.io/)**: An S3-compatible object storage service used for storing raw and labeled data.
*   **[PostgreSQL](https://www.postgresql.org/)**: Serves as the metadata database for Airflow.

## Getting Started

This platform is designed to be run using Docker and Docker Compose.

### Prerequisites

*   [Docker](https://docs.docker.com/get-docker/)
*   [Docker Compose](https://docs.docker.com/compose/install/)

### Quick Start

1.  **Clone the repository:**
    ```bash
    git clone <repository-url>
    cd llm_annotation
    ```

2.  **Follow the setup guide:**
    The complete setup process, including initial configuration and service setup, is documented in the manual.

    **>> [Read the Full Setup Manual](./MANUAL.md)**

---

*This project is configured to easily connect and transfer data between MinIO storage and Label Studio projects, with Airflow DAGs automating the workflow.*
