from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_recon.shared.models import Document


class DocumentRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_id(
        self,
        document_id: UUID,
        tenant_id: UUID,
    ) -> Document | None:
        statement = select(Document).where(
            Document.id == document_id,
            Document.tenant_id == tenant_id,
        )

        return self.session.scalars(statement).one_or_none()
