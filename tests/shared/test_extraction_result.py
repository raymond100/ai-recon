from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from ai_recon.shared.models import ExtractionResult
from ai_recon.shared.repositories import ExtractionResultRepository


def test_extraction_result_requires_unique_document_version(
    db_session_factory: sessionmaker[Session],
) -> None:
    document_version_id = uuid4()

    with db_session_factory.begin() as session:
        first_result = ExtractionResult(
            document_version_id=document_version_id,
            result_data={"invoice_number": "INV-001"},
        )
        session.add(first_result)
        session.flush()

        duplicate_result = ExtractionResult(
            document_version_id=document_version_id,
            result_data={"invoice_number": "INV-001"},
        )

        with pytest.raises(IntegrityError):
            with session.begin_nested():
                session.add(duplicate_result)
                session.flush()


def test_get_extraction_result_by_document_version_id(
    db_session_factory: sessionmaker[Session],
) -> None:
    document_version_id = uuid4()

    with db_session_factory.begin() as session:
        extraction_result = ExtractionResult(
            document_version_id=document_version_id,
            result_data={"invoice_number": "INV-001"},
        )
        session.add(extraction_result)
        session.flush()

        repository = ExtractionResultRepository(session)
        result = repository.get_by_document_version_id(document_version_id)

        assert result is not None
        assert result.document_version_id == document_version_id
        assert result.result_data == {"invoice_number": "INV-001"}


def test_save_extraction_result_returns_existing_result_on_retry(
    db_session_factory: sessionmaker[Session],
) -> None:
    document_version_id = uuid4()

    with db_session_factory.begin() as session:
        repository = ExtractionResultRepository(session)

        first_result = ExtractionResult(
            document_version_id=document_version_id,
            result_data={"invoice_number": "INV-001"},
        )
        session.add(first_result)
        session.flush()

        first_result_id = first_result.id

        retry_result = repository.save(
            document_version_id=document_version_id,
            result_data={"invoice_number": "INV-001"},
        )

        assert retry_result.id == first_result_id
        assert retry_result.result_data == {"invoice_number": "INV-001"}


def test_save_allows_different_document_versions(
    db_session_factory: sessionmaker[Session],
) -> None:
    first_document_version_id = uuid4()
    second_document_version_id = uuid4()

    with db_session_factory.begin() as session:
        repository = ExtractionResultRepository(session)

        first_result = repository.save(
            document_version_id=first_document_version_id,
            result_data={"invoice_number": "INV-001"},
        )

        second_result = repository.save(
            document_version_id=second_document_version_id,
            result_data={"invoice_number": "INV-002"},
        )

        assert first_result.id != second_result.id
        assert first_result.document_version_id == first_document_version_id
        assert second_result.document_version_id == second_document_version_id
