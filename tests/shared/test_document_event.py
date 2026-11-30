
from uuid import uuid4

import pytest
from pydantic import ValidationError

from ai_recon.shared.events import (
    DocumentUploadedEvent,
    DocumentUploadedPayload,
)


def test_document_uploaded_event_creation() -> None:
    document_id = uuid4()

    event = DocumentUploadedEvent(
        tenant_id=uuid4(),
        correlation_id=uuid4(),
        payload=DocumentUploadedPayload(
            document_id=document_id,
            filename="invoice.pdf",
        ),
    )

    assert event.event_type == "DocumentUploaded"
    assert event.schema_version == 1
    assert event.payload.document_id == document_id
    assert event.payload.filename == "invoice.pdf"


def test_invalid_payload_is_rejected() -> None:
    with pytest.raises(ValidationError):
        DocumentUploadedEvent(
            tenant_id=uuid4(),
            correlation_id=uuid4(),
            payload={
                "document_id": "not-a-uuid",
                "filename": "invoice.pdf",
            },
        )


def test_event_serialization_round_trip() -> None:
    event = DocumentUploadedEvent(
        tenant_id=uuid4(),
        correlation_id=uuid4(),
        payload=DocumentUploadedPayload(
            document_id=uuid4(),
            filename="invoice.pdf",
        ),
    )

    restored = DocumentUploadedEvent.model_validate_json(
        event.model_dump_json()
    )

    assert restored == event
