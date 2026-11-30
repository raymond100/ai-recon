from uuid import uuid4

import pytest
from pydantic import ValidationError

from ai_recon.shared.events import EventEnvelope
from ai_recon.shared.events import DocumentUploadedPayload


def test_event_envelope_creation() -> None:
    tenant_id = uuid4()
    correlation_id = uuid4()
    document_id = uuid4()

    event = EventEnvelope(
        event_type="DocumentUploaded",
        tenant_id=tenant_id,
        correlation_id=correlation_id,
        payload=DocumentUploadedPayload(
                   document_id=document_id,
                   filename="invoice.pdf",
               )
    )

    assert event.event_type == "DocumentUploaded"
    assert event.tenant_id == tenant_id
    assert event.payload.document_id == document_id
    assert event.payload.filename == "invoice.pdf"


def test_event_is_immutable() -> None:
    event = EventEnvelope(
        event_type="DocumentUploaded",
        tenant_id=uuid4(),
        correlation_id=uuid4(),
        payload={},
    )

    with pytest.raises(ValidationError):
        event.event_type = "SomethingElse"  # type: ignore[misc]


def test_unknown_fields_are_rejected() -> None:
    with pytest.raises(ValidationError):
        EventEnvelope(
            event_type="DocumentUploaded",
            tenant_id=uuid4(),
            correlation_id=uuid4(),
            payload={},
            unexpected_field="value",
        )