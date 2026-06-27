from datetime import datetime

from pydantic import BaseModel, HttpUrl, ConfigDict


class RepositoryCreate(BaseModel):
    repo_url: HttpUrl


class RepositoryResponse(BaseModel):
    id: int
    user_id: str
    repo_url: str
    status: str
    created_at: datetime
    updated_at: datetime
    processing_time_seconds: float | None = None
    
    model_config = ConfigDict(
        from_attributes=True
    )