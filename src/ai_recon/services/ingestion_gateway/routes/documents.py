from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from ai_recon.services.ingestion_gateway.dependencies import (
    get_db_session,
    get_tenant_id,
)
from ai_recon.services.ingestion_gateway.document_ingestion import (
    DocumentIngestionService,
)
from ai_recon.services.ingestion_gateway.schemas.documents import (
    DocumentIngestionRequest,
    DocumentIngestionResponse,
)

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post(
    "",
    response_model=DocumentIngestionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_document(
    payload: DocumentIngestionRequest,
    session: Annotated[Session, Depends(get_db_session)],
    tenant_id: Annotated[UUID, Depends(get_tenant_id)],
) -> DocumentIngestionResponse:
    with session.begin():
        service = DocumentIngestionService(session)
        document, version = service.ingest(
            tenant_id=tenant_id,
            original_filename=payload.original_filename,
            storage_key=payload.storage_key,
            sha256=payload.sha256,
        )

    return DocumentIngestionResponse(
        document_id=document.id,
        document_version_id=version.id,
    )
