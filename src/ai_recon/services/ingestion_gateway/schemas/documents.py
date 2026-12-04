from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DocumentIngestionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    original_filename: str = Field(min_length=1, max_length=255)
    storage_key: str = Field(min_length=1, max_length=500)
    sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")


class DocumentIngestionResponse(BaseModel):
    document_id: UUID
    document_version_id: UUID
