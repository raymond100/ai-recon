from uuid import uuid4

import pytest
from pydantic import ValidationError

from ai_recon.shared.events import DocumentUploadedPayload, EventEnvelope


def test_event_envelope_creation() -> None:
    tenant_id = uuid4()
    correlation_id = uuid4()
    document_id = uuid4()

    event: EventEnvelope[DocumentUploadedPayload] = EventEnvelope(
        event_type="DocumentUploaded",
        tenant_id=tenant_id,
        correlation_id=correlation_id,
        payload=DocumentUploadedPayload(
            document_id=document_id,
            filename="invoice.pdf",
        ),
    )

    assert event.event_type == "DocumentUploaded"
    assert event.tenant_id == tenant_id
    assert event.payload.document_id == document_id
    assert event.payload.filename == "invoice.pdf"


def test_event_is_immutable() -> None:
    event: EventEnvelope[DocumentUploadedPayload] = EventEnvelope(
        event_type="DocumentUploaded",
        tenant_id=uuid4(),
        correlation_id=uuid4(),
        payload=DocumentUploadedPayload(
            document_id=uuid4(),
            filename="invoice.pdf",
        ),
    )

    with pytest.raises(ValidationError):
        event.event_type = "SomethingElse"


def test_unknown_fields_are_rejected() -> None:
    with pytest.raises(ValidationError):
        EventEnvelope[DocumentUploadedPayload].model_validate(
            {
                "event_type": "DocumentUploaded",
                "tenant_id": str(uuid4()),
                "correlation_id": str(uuid4()),
                "payload": {
                    "document_id": str(uuid4()),
                    "filename": "invoice.pdf",
                },
                "unexpected_field": "value",
            }
        )
