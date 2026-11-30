from uuid import UUID

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy import update
from sqlalchemy.orm import Session

from ai_recon.shared.models import ConsumerEventState


class ConsumerEventStateRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def claim_event(
        self,
        event_id: UUID,
        consumer_name: str,
        worker_id: str,
    ) -> bool:
        statement = (
            insert(ConsumerEventState)
            .values(
                event_id=event_id,
                consumer_name=consumer_name,
                status="PROCESSING",
                attempt_count=1,
                locked_by=worker_id,
            )
            .on_conflict_do_nothing(
                index_elements=[
                    ConsumerEventState.event_id,
                    ConsumerEventState.consumer_name,
                ]
            )
            .returning(ConsumerEventState.event_id)
        )

        result = self.session.execute(statement)
       
        return result.scalar_one_or_none() is not None


    def complete_event(
        self,
        event_id: UUID,
        consumer_name: str,
        worker_id: str,
    ) -> bool:
        statement = (
            update(ConsumerEventState)
            .where(
                ConsumerEventState.event_id == event_id,
                ConsumerEventState.consumer_name == consumer_name,
                ConsumerEventState.status == "PROCESSING",
                ConsumerEventState.locked_by == worker_id,
            )
            .values(
                status="COMPLETED",
                locked_by=None,
                lease_expires_at=None,
            )
            .returning(ConsumerEventState.event_id)
        )

        result = self.session.execute(statement)

        return result.scalar_one_or_none() is not None


    def fail_event(
        self,
        event_id: UUID,
        consumer_name: str,
        worker_id: str,
    ) -> bool:
        statement = (
            update(ConsumerEventState)
            .where(
                ConsumerEventState.event_id == event_id,
                ConsumerEventState.consumer_name == consumer_name,
                ConsumerEventState.status == "PROCESSING",
                ConsumerEventState.locked_by == worker_id,
            )
            .values(
                status="FAILED",
                locked_by=None,
                lease_expires_at=None,
            )
            .returning(ConsumerEventState.event_id)
        )

        result = self.session.execute(statement)

        return result.scalar_one_or_none() is not None