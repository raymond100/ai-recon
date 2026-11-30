from uuid import uuid4

from sqlalchemy.orm import sessionmaker, Session

from ai_recon.shared.models.consumer_event_state import ConsumerEventState
from ai_recon.shared.repositories import ConsumerEventStateRepository

from concurrent.futures import ThreadPoolExecutor

from threading import Barrier

from sqlalchemy import select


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

        assert claimed is True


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

        assert first_claim is True

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        second_claim = repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-2",
        )

        assert second_claim is False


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

        assert extraction_claim is True

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        audit_claim = repository.claim_event(
            event_id=event_id,
            consumer_name="audit-worker",
            worker_id="worker-2",
        )

        assert audit_claim is True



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

            return repository.claim_event(
                event_id=event_id,
                consumer_name="extraction-worker",
                worker_id=worker_id,
            )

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
        assert claimed is True

        completed = repository.complete_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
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

        repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        completed = repository.complete_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-2",
        )

        assert completed is False



def test_event_cannot_be_completed_twice(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        first_completion = repository.complete_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        second_completion = repository.complete_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        assert first_completion is True
        assert second_completion is False



def test_worker_can_fail_own_event(
    db_session_factory: sessionmaker[Session],
) -> None:
    event_id = uuid4()

    with db_session_factory.begin() as session:
        repository = ConsumerEventStateRepository(session)

        repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        failed = repository.fail_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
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

        repository.claim_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-1",
        )

        failed = repository.fail_event(
            event_id=event_id,
            consumer_name="extraction-worker",
            worker_id="worker-2",
        )

        assert failed is False