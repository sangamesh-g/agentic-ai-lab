from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    app_name: str
    jwt_algorithm: str
    repo_dir: str = Field(
        validation_alias="REPOSITORIES_PATH"
    )

    # celery
    celery_broker_url: str
    celery_result_backend: str

    
    #redis
    redis_host: str = Field(
        validation_alias="REDIS_HOST"
    )
    redis_port: str = Field(
        validation_alias="REDIS_PORT"
    )
    redis_db: str = Field(
        validation_alias="REDIS_DB"
    )
    redis_username: str = Field(
        validation_alias="REDIS_USERNAME"
    )
    redis_password: str = Field(
        validation_alias="REDIS_PASSWORD"
    )


    # Cache
    cache_retrieval_ttl: int = Field(
        validation_alias="CACHE_RETRIEVAL_TTL",
    )

    cache_llm_ttl: int = Field(
        validation_alias="CACHE_LLM_TTL",
    )

    cache_embedding_ttl: int = Field(
        validation_alias="CACHE_EMBEDDING_TTL",
    )

    cache_prompt_ttl: int = Field(
        validation_alias="CACHE_PROMPT_TTL",
    )

    cache_fake_llm_ttl: int = Field(
        validation_alias="CACHE_FAKE_LLM_TTL",
    )

    cache_default_ttl: int = Field(
        validation_alias="CACHE_DEFAULT_TTL",
    )

    cache_key_prefix: str = Field(
        validation_alias="CACHE_KEY_PREFIX",
    )

    fake_llm: bool = Field(
        validation_alias="FAKE_LLM",
    )
    fake_llm_responses_file: str = "logs/fake_llm_responses.jsonl"

    embedding_model: str = Field(
        validation_alias="EMBEDDING_MODEL"
    )
    cross_encoder_model: str = Field(
        validation_alias="CROSS_ENCODER_MODEL"
    )
    qdrant_path: str | None = None
    # qdrant_url: str
    # qdrant_api_key: str | None = None

    jwt_public_key: str | None = None
    database_url: str | None = None
    checkpointer_url: str | None = None

    llm_provider: str | None 
    llm_base_url: str | None 
    llm_api_key: str | None
    llm_model: str | None

    opik_api_key: str | None
    opik_workspace: str | None
    opik_project: str | None

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )

'''
Pydantic Settings automatically reads values from:

1. Environment variables
2. .env file
3. Default values in class
'''

settings = Settings()