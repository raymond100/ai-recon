from uuid import UUID

from sqlalchemy.orm import Session

from ai_recon.shared.models import Document, DocumentVersion
from ai_recon.shared.repositories import DocumentVersionRepository


class DocumentIngestionService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.document_version_repository = DocumentVersionRepository(session)

    def ingest(
        self,
        tenant_id: UUID,
        original_filename: str,
        storage_key: str,
        sha256: str,
    ) -> tuple[Document, DocumentVersion]:
        document = Document(tenant_id=tenant_id)

        self.session.add(document)
        self.session.flush()

        version = self.document_version_repository.create_for_document(
            document_id=document.id,
            tenant_id=tenant_id,
            original_filename=original_filename,
            storage_key=storage_key,
            sha256=sha256,
        )

        return document, version
