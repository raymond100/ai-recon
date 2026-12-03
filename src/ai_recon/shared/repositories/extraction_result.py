from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ai_recon.shared.models import ExtractionResult


class ExtractionResultRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_document_version_id(
        self,
        document_version_id: UUID,
    ) -> ExtractionResult | None:
        statement = select(ExtractionResult).where(
            ExtractionResult.document_version_id == document_version_id
        )
        return self.session.scalars(statement).one_or_none()

    def save(
        self,
        document_version_id: UUID,
        result_data: dict[str, Any],
    ) -> ExtractionResult:
        statement = (
            insert(ExtractionResult)
            .values(
                document_version_id=document_version_id,
                result_data=result_data,
            )
            .on_conflict_do_nothing(index_elements=[ExtractionResult.document_version_id])
            .returning(ExtractionResult)
        )

        inserted_result = self.session.scalars(statement).one_or_none()

        if inserted_result is not None:
            return inserted_result

        existing_result = self.get_by_document_version_id(document_version_id)

        if existing_result is None:
            raise RuntimeError("Extraction result was not inserted or found after conflict.")

        return existing_result
