from uuid import uuid4
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import sessionmaker, Session

from ai_recon.shared.models.consumer_event_state import ConsumerEventState
from ai_recon.shared.repositories import ConsumerEventStateRepository

from concurrent.futures import ThreadPoolExecutor

from threading import Barrier

from sqlalchemy import select, update


def test_first_worker_claims_event(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        claimed = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        assert claimed is not None
        assert claimed.claim_version == 1


def test_second_worker_cannot_claim_same_event(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        first_claim = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        assert first_claim is not None

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        second_claim = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-2",
        )

        assert second_claim is None


def test_different_consumer_can_claim_same_event(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        extraction_claim = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        assert extraction_claim is not None

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        audit_claim = repository.claim_event(
            event_id=event_id,
            consumer_name="audit-worker",
            worker_id="worker-2",
        )

        assert audit_claim is not None



def test_concurrent_workers_only_one_claims_event(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()
    barrier = Barrier(2)

    def claim(worker_id: str) -> bool:
        with db_session_factory.begin() as session:
            repository = ConsumerEventStateRepository(session)

            # Wait until both workers are ready.
            barrier.wait(timeout=5)

            claim = repository.claim_event(
                event_id=event_id,
                consumer_name="extraction-worker",
                worker_id=worker_id,
            )

            return claim is not None

    with ThreadPoolExecutor(max_workers=2) as executor:
        future_1 = executor.submit(claim, "worker-1")
        future_2 = executor.submit(claim, "worker-2")

        results = [
            future_1.result(timeout=10),
            future_2.result(timeout=10),
        ]

    assert sorted(results) == [False, True]



def test_worker_can_complete_own_event(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        claimed = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )
        assert claimed is not None

        completed = repository.complete_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
            claim_version=claimed.claim_version
        )

        assert completed is True

        statement = select(ConsumerEventState).where(
            ConsumerEventState.event_id == event_id,
            ConsumerEventState.consumer_name == "extraction-worker",
        )

        state = session.scalar(statement)

        assert state is not None
        assert state.status == "COMPLETED"
        assert state.locked_by is None
        assert state.lease_expires_at is None



def test_worker_cannot_complete_another_workers_event(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        claimed = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        completed = repository.complete_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-2",
            claim_version=claimed.claim_version
        )

        assert completed is False



def test_event_cannot_be_completed_twice(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        claimed = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        first_completion = repository.complete_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
            claim_version=claimed.claim_version
        )

        second_completion = repository.complete_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
            claim_version=claimed.claim_version
        )

        assert first_completion is True
        assert second_completion is False



def test_worker_can_fail_own_event(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        claimed = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        failed = repository.fail_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
            claim_version=claimed.claim_version
        )

        assert failed is True

        state = session.scalar(
            select(ConsumerEventState).where(
                ConsumerEventState.event_id == event_id,
                ConsumerEventState.consumer_name == "extraction-worker",
            )
        )

        assert state is not None
        assert state.status == "FAILED"
        assert state.locked_by is None



def test_worker_cannot_fail_another_workers_event(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        claimed = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        failed = repository.fail_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-2",
            claim_version=claimed.claim_version
        )

        assert failed is False



def test_worker_can_claim_event_after_lease_expires(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        first_claim = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        assert first_claim is not None
        assert first_claim.claim_version == 1

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        rejected_claim = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-2",
        )

        assert rejected_claim is None

    # Simulate expiration without waiting five minutes.
    with db_session_factory.begin() as session:
        session.execute(
            update(ConsumerEventState)
            .where(
                ConsumerEventState.event_id == event_id,
                ConsumerEventState.consumer_name == "extraction-worker",
            )
            .values(
                lease_expires_at=datetime.now(UTC) - timedelta(minutes=1)
            )
        )

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        second_claim = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-2",
        )

        assert second_claim is not None
        assert second_claim.claim_version == 2
        assert second_claim.worker_id == "worker-2"


def test_stale_worker_cannot_complete_event_after_takeover(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()

    # Worker A claims version 1.
    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        worker_a_claim = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        assert worker_a_claim is not None
        assert worker_a_claim.claim_version == 1

    # Expire Worker A's lease.
    with db_session_factory.begin() as session:
        session.execute(
            update(ConsumerEventState)
            .where(
                ConsumerEventState.event_id == event_id,
                ConsumerEventState.consumer_name == "extraction-worker",
            )
            .values(
                lease_expires_at=datetime.now(UTC) - timedelta(minutes=1)
            )
        )

    # Worker B takes over with version 2.
    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        worker_b_claim = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-2",
        )

        assert worker_b_claim is not None
        assert worker_b_claim.claim_version == 2

    # Worker A wakes up and tries to complete using stale version 1.
    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        completed = repository.complete_event(
            event_id=event_id,
            consumer_name=worker_a_claim.consumer_name,
            worker_id=worker_a_claim.worker_id,
            claim_version=worker_a_claim.claim_version,
        )

        assert completed is False


def test_worker_cannot_complete_event_after_lease_expires(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()

    # 1. Worker A claims version 1.
    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        worker_a_claim = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        assert worker_a_claim is not None
        assert worker_a_claim.claim_version == 1

    # 2. Expire Worker A's lease.
    with db_session_factory.begin() as session:
        session.execute(
            update(ConsumerEventState)
            .where(
                ConsumerEventState.event_id == event_id,
                ConsumerEventState.consumer_name == "extraction-worker",
            )
            .values(
                lease_expires_at=datetime.now(UTC) - timedelta(minutes=1)
            )
        )

    # 3. Nobody takes over.

    # 4. Worker A attempts completion using version 1.
    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        completed = repository.complete_event(
            event_id=event_id,
            consumer_name=worker_a_claim.consumer_name,
            worker_id=worker_a_claim.worker_id,
            claim_version=worker_a_claim.claim_version,
        )

        # 5. Completion must be rejected.
        assert completed is False


def test_worker_cannot_fail_event_after_lease_expires(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()

    # 1. Worker A claims version 1.
    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        claim = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        assert claim is not None
        assert claim.claim_version == 1

    # 2. Expire the lease.
    with db_session_factory.begin() as session:
        session.execute(
            update(ConsumerEventState)
            .where(
                ConsumerEventState.event_id == event_id,
                ConsumerEventState.consumer_name == "extraction-worker",
            )
            .values(
                lease_expires_at=datetime.now(UTC) - timedelta(minutes=1)
            )
        )

    # 3. Worker A tries to fail the event using its old ownership.
    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        failed = repository.fail_event(
            event_id=event_id,
            consumer_name=claim.consumer_name,
            worker_id=claim.worker_id,
            claim_version=claim.claim_version
        )

        assert failed is False


def test_stale_worker_cannot_fail_event_after_takeover(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()

    # Worker A claims version 1.
    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)
        claim_a = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )
        assert claim_a is not None

    # Expire A's lease.
    with db_session_factory.begin() as session:
        session.execute(
            update(ConsumerEventState)
            .where(
                ConsumerEventState.event_id == event_id,
                ConsumerEventState.consumer_name == "extraction-worker",
            )
            .values(
                lease_expires_at=datetime.now(UTC) - timedelta(minutes=1)
            )
        )

    # Worker B takes over with version 2.
    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)
        claim_b = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-2",
        )
        assert claim_b is not None
        assert claim_b.claim_version == 2

    # A tries to fail the event using its stale version 1 claim.
    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)
        failed = repository.fail_event(
            event_id=event_id,
            consumer_name=claim_a.consumer_name,
            worker_id=claim_a.worker_id,
            claim_version=claim_a.claim_version,
        )

        assert failed is False



def test_worker_cannot_claim_event_before_retry_time(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()
    retry_at = datetime.now(UTC) + timedelta(hours=1)

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        # Create the event in a retry-waiting state.
        session.add(
            ConsumerEventState(
                event_id=event_id,
                consumer_name="extraction-worker",
                status="PENDING",
                attempt_count=1,
                next_attempt_at=retry_at,
            )
        )

        claim = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        assert claim is None        



def test_worker_can_claim_event_after_retry_time(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()
    retry_at = datetime.now(UTC) - timedelta(minutes=1)

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        session.add(
            ConsumerEventState(
                event_id=event_id,
                consumer_name="extraction-worker",
                status="PENDING",
                attempt_count=1,
                next_attempt_at=retry_at,
            )
        )

        claim = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        assert claim is not None



def test_worker_can_schedule_retry_after_transient_failure(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        claim = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )
        assert claim is not None

        failed = repository.fail_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
            claim_version=claim.claim_version,
            retry_delay=timedelta(seconds=60),
        )

        assert failed is True

        state = session.get(
            ConsumerEventState,
            (event_id, "extraction-worker"),
        )

        assert state is not None
        assert state.status == "PENDING"
        assert state.next_attempt_at is not None
        assert state.locked_by is None
        assert state.lease_expires_at is None




def test_event_becomes_failed_after_max_attempts(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        for _ in range(5):
            claim = repository.claim_event(
                event_id=event_id,
                consumer_name="extraction-worker",
                worker_id="worker-1",
            )

            assert claim is not None

            failed = repository.fail_event(
                event_id=event_id,
                consumer_name="extraction-worker",
                worker_id="worker-1",
                claim_version=claim.claim_version,
                retry_delay=timedelta(seconds=0),
            )

            assert failed is True

        state = session.get(
            ConsumerEventState,
            (event_id, "extraction-worker"),
        )

        assert state is not None
        assert state.attempt_count == 5
        assert state.status == "FAILED"
        assert state.next_attempt_at is None