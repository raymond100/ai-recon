from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ai_recon.shared.models import Document, DocumentVersion


class DocumentVersionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_id(
        self,
        document_version_id: UUID,
        tenant_id: UUID,
    ) -> DocumentVersion | None:
        statement = (
            select(DocumentVersion)
            .join(Document, DocumentVersion.document_id == Document.id)
            .where(
                DocumentVersion.id == document_version_id,
                Document.tenant_id == tenant_id,
            )
        )
        return self.session.scalars(statement).one_or_none()

    def create_for_document(
        self,
        document_id: UUID,
        tenant_id: UUID,
        original_filename: str,
        storage_key: str,
        sha256: str,
    ) -> DocumentVersion:
        document_statement = (
            select(Document)
            .where(
                Document.id == document_id,
                Document.tenant_id == tenant_id,
            )
            .with_for_update()
        )

        document = self.session.scalars(document_statement).one_or_none()

        if document is None:
            raise ValueError("Document not found for this tenant.")

        latest_version_statement = select(func.max(DocumentVersion.version_number)).where(
            DocumentVersion.document_id == document_id
        )

        latest_version = self.session.scalar(latest_version_statement)
        next_version_number = (latest_version or 0) + 1

        version = DocumentVersion(
            document_id=document_id,
            version_number=next_version_number,
            original_filename=original_filename,
            storage_key=storage_key,
            sha256=sha256,
        )

        self.session.add(version)
        self.session.flush()

        return version
