from pydantic import BaseModel


class GitExecutionRequest(BaseModel):

    repository_url: str

    branch: str

    commit_message: str

    push: bool = True


class GitExecutionResult(BaseModel):

    branch: str

    changes_detected: bool

    commit_created: bool

    pushed: bool

    commit_sha: str | None = None

    commit_message: str | None = None