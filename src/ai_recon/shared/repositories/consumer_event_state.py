from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import case, func, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from ai_recon.shared.models import ConsumerEventState

MAX_ATTEMPTS = 5


@dataclass(frozen=True)
class EventClaim:
    event_id: UUID
    consumer_name: str
    worker_id: str
    claim_version: int


class ConsumerEventStateRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def claim_event(
        self,
        event_id: UUID,
        consumer_name: str,
        worker_id: str,
    ) -> EventClaim | None:
        lease_duration = timedelta(minutes=5)

        statement = (
            insert(ConsumerEventState)
            .values(
                event_id=event_id,
                consumer_name=consumer_name,
                status="PROCESSING",
                attempt_count=1,
                locked_by=worker_id,
                lease_expires_at=func.now() + lease_duration,
                claim_version=1,
            )
            .on_conflict_do_update(
                index_elements=[
                    ConsumerEventState.event_id,
                    ConsumerEventState.consumer_name,
                ],
                set_={
                    "status": "PROCESSING",
                    "attempt_count": ConsumerEventState.attempt_count + 1,
                    "locked_by": worker_id,
                    "lease_expires_at": func.now() + lease_duration,
                    "claim_version": ConsumerEventState.claim_version + 1,
                    "next_attempt_at": None,
                    "updated_at": func.now(),
                },
                where=(
                    (
                        (ConsumerEventState.status == "PROCESSING")
                        & (ConsumerEventState.lease_expires_at <= func.now())
                    )
                    | (
                        (ConsumerEventState.status == "PENDING")
                        & (
                            (ConsumerEventState.next_attempt_at.is_(None))
                            | (ConsumerEventState.next_attempt_at <= func.now())
                        )
                    )
                ),
            )
            .returning(
                ConsumerEventState.event_id,
                ConsumerEventState.claim_version,
            )
        )

        result = self.session.execute(statement)
        row = result.one_or_none()

        if row is None:
            return None

        return EventClaim(
            event_id=row.event_id,
            consumer_name=consumer_name,
            worker_id=worker_id,
            claim_version=row.claim_version,
        )

    def complete_event(
        self,
        event_id: UUID,
        consumer_name: str,
        worker_id: str,
        claim_version: int,
    ) -> bool:
        statement = (
            update(ConsumerEventState)
            .where(
                ConsumerEventState.event_id == event_id,
                ConsumerEventState.consumer_name == consumer_name,
                ConsumerEventState.status == "PROCESSING",
                ConsumerEventState.locked_by == worker_id,
                ConsumerEventState.claim_version == claim_version,
                ConsumerEventState.lease_expires_at > func.now(),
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
        claim_version: int,
        retry_delay: timedelta | None = None,
    ) -> bool:
        status_value: str | ColumnElement[str]
        next_attempt_value: datetime | None | ColumnElement[datetime | None]

        if retry_delay is None:
            status_value = "FAILED"
            next_attempt_value = None
        else:
            status_value = case(
                (
                    ConsumerEventState.attempt_count < MAX_ATTEMPTS,
                    "PENDING",
                ),
                else_="FAILED",
            )

            next_attempt_value = case(
                (
                    ConsumerEventState.attempt_count < MAX_ATTEMPTS,
                    func.now() + retry_delay,
                ),
                else_=None,
            )

        statement = (
            update(ConsumerEventState)
            .where(
                ConsumerEventState.event_id == event_id,
                ConsumerEventState.consumer_name == consumer_name,
                ConsumerEventState.status == "PROCESSING",
                ConsumerEventState.locked_by == worker_id,
                ConsumerEventState.claim_version == claim_version,
                ConsumerEventState.lease_expires_at > func.now(),
            )
            .values(
                status=status_value,
                locked_by=None,
                lease_expires_at=None,
                next_attempt_at=next_attempt_value,
                updated_at=func.now(),
            )
            .returning(ConsumerEventState.event_id)
        )

        result = self.session.execute(statement)

        return result.scalar_one_or_none() is not None
