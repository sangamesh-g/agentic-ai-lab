from pydantic import Field, SecretStr, computed_field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str
    jwt_algorithm: str
    repo_dir: str = Field(validation_alias="REPOSITORIES_PATH")

    # celery
    celery_broker_url: str
    celery_result_backend: str

    # redis
    redis_host: str = Field(validation_alias="REDIS_HOST")
    redis_port: str = Field(validation_alias="REDIS_PORT")
    redis_db: str = Field(validation_alias="REDIS_DB")
    redis_username: str = Field(validation_alias="REDIS_USERNAME")
    redis_password: str = Field(validation_alias="REDIS_PASSWORD")

    # Cache
    cache_retrieval_ttl: int = Field(
        validation_alias="CACHE_RETRIEVAL_TTL", default=31536000
    )

    cache_llm_ttl: int = Field(validation_alias="CACHE_LLM_TTL", default=31536000)

    cache_fake_llm_ttl: int = Field(
        validation_alias="CACHE_FAKE_LLM_TTL", default=31536000
    )

    cache_default_ttl: int = Field(
        validation_alias="CACHE_DEFAULT_TTL", default=31536000
    )

    cache_key_prefix: str = Field(
        validation_alias="CACHE_KEY_PREFIX", default="github-rag"
    )

    fake_llm: bool = Field(
        validation_alias="FAKE_LLM",
    )
    fake_llm_responses_file: str = "logs/fake_llm_responses.jsonl"

    embedding_model: str = Field(
        validation_alias="EMBEDDING_MODEL",
        default="sentence-transformers/all-MiniLM-L6-v2",
    )
    cross_encoder_model: str = Field(
        validation_alias="CROSS_ENCODER_MODEL",
        default="cross-encoder/ms-marco-MiniLM-L-6-v2",
    )
    qdrant_path: str | None = None
    qdrant_url: str | None = None
    # qdrant_url: str
    # qdrant_api_key: str | None = None

    jwt_public_key: str | None = None
    database_url: str | None = None
    checkpointer_url: str | None = None

    llm_provider: str | None
    llm_base_url: str | None
    llm_api_keys: list[SecretStr] = Field(default_factory=list, repr=False)
    llm_api_key: SecretStr | None = Field(default=None, exclude=True, repr=False)
    llm_model: str | None

    opik_api_key: str | None
    opik_workspace: str | None
    opik_project_name: str | None
    enable_tracing: bool = False
    environment: str | None = None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @model_validator(mode="after")
    def normalize_llm_api_keys(self) -> "Settings":
        keys = self.llm_api_keys
        if "llm_api_keys" not in self.model_fields_set and self.llm_api_key is not None:
            keys = [self.llm_api_key]
        values = (key.get_secret_value().strip() for key in keys)
        self.llm_api_keys = [SecretStr(value) for value in dict.fromkeys(values) if value]
        return self

    @computed_field
    @property
    def redis_url(self) -> str:

        if self.redis_username:
            return (
                f"redis://"
                f"{self.redis_username}:"
                f"{self.redis_password or ''}"
                f"@"
                f"{self.redis_host}:"
                f"{self.redis_port}/"
                f"{self.redis_db}"
            )

        if self.redis_password:
            return (
                f"redis://:"
                f"{self.redis_password}"
                f"@"
                f"{self.redis_host}:"
                f"{self.redis_port}/"
                f"{self.redis_db}"
            )

        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"


"""
Pydantic Settings automatically reads values from:

1. Environment variables
2. .env file
3. Default values in class
"""


settings = Settings()
