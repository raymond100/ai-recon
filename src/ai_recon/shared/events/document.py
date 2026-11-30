
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from ai_recon.shared.events.base import EventEnvelope


class DocumentUploadedPayload(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )

    document_id: UUID
    filename: str


class DocumentUploadedEvent(EventEnvelope[DocumentUploadedPayload]):
    event_type: Literal["DocumentUploaded"] = "DocumentUploaded"
    schema_version: Literal[1] = 1
