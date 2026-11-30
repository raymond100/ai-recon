from datetime import UTC, datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class EventEnvelope[PayloadT: BaseModel](BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )

    event_id: UUID = Field(default_factory=uuid4)
    event_type: str
    schema_version: int = Field(default=1, ge=1)

    correlation_id: UUID
    causation_id: UUID | None = None

    occurred_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC)
    )

    tenant_id: UUID
    payload: PayloadT