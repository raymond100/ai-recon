from uuid import uuid4

from sqlalchemy.orm import Session, sessionmaker

from ai_recon.shared.models import Document
from ai_recon.shared.repositories.document import DocumentRepository


def test_tenant_cannot_retrieve_another_tenants_document(
    db_session_factory: sessionmaker[Session],
) -> None:
    tenant_a_id = uuid4()
    tenant_b_id = uuid4()

    with db_session_factory() as session:
        document = Document(tenant_id=tenant_a_id)
        session.add(document)
        session.commit()

        repository = DocumentRepository(session)

        # Owner can retrieve the document.
        assert (
            repository.get_by_id(
                document.id,
                tenant_a_id,
            )
            is not None
        )

        # Another tenant cannot retrieve it.
        assert (
            repository.get_by_id(
                document.id,
                tenant_b_id,
            )
            is None
        )
