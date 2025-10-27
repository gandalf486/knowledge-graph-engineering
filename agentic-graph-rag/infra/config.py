from pydantic import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # General
    ENV: str = "dev"
    LOG_LEVEL: str = "INFO"

    # Service URLs
    ONTOLOGY_SERVICE_URL: str = "http://localhost:8004"
    ENTITY_EXTRACTION_URL: str = "http://localhost:8002"
    EMBEDDING_SERVICE_URL: str = "http://localhost:8003"
    GRAPH_SERVICE_URL: str = "http://localhost:8001"
    RETRIEVAL_ORCHESTRATOR_URL: str = "http://localhost:8005"

    # Message Queue
    MQ_HOST: str = "localhost"
    MQ_PORT: int = 5672
    MQ_USER: str = "guest"
    MQ_PASSWORD: str = "guest"
    MQ_INGESTION_QUEUE: str = "ingestion_pipeline"

    class Config:
        env_file = ".env"

settings = Settings()
