from pydantic import BaseModel, Field, model_validator

class ChunkLookupRequest(BaseModel):

    id: int | None = Field(
        default=None,
        description="Known chunk id if available."
    )

    qualified_name: str | None = Field(
        default=None,
        description=(
            "Qualified name of the chunk to retrieve. "
            "Examples: 'UserService.login', 'AuthController'."
        ),
    )

    file_path: str | None = Field(
        default=None,
        description=(
            "Optional repository-relative file path. "
            "If provided without qualified_name, all chunks in the file are returned."
        ),
    )

    @model_validator(mode="after")
    def validate_request(self):
        if not self.qualified_name and not self.file_path:
            raise ValueError(
                "Either qualified_name or file_path must be provided."
            )
        return self


class SymbolLookupRequest(BaseModel):

    id: int | None = Field(
        default=None,
        description="Known symbol id if available."
    )

    qualified_name: str | None = Field(
        default=None,
        description=(
            "Qualified symbol name. "
            "Examples: 'UserService.login', 'Settings.API_KEY'."
        ),
    )

    file_path: str | None = Field(
        default=None,
        description=(
            "Optional repository-relative file path. "
            "If provided without qualified_name, all symbols in the file are returned."
        ),
    )


    @model_validator(mode="after")
    def validate_request(self):
        if not self.qualified_name and not self.file_path:
            raise ValueError(
                "Either qualified_name or file_path must be provided."
            )
        return self
