import os
from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, create_engine, delete
from sqlalchemy.orm import Session, sessionmaker

from ai_recon.shared.db import Base
from ai_recon.shared.models import ConsumerEventState


@pytest.fixture(scope="session")
def db_engine() -> Iterator[Engine]:
    database_url = os.environ["AI_RECON_TEST_DATABASE_URL"]

    engine = create_engine(database_url)

    Base.metadata.create_all(engine)

    yield engine

    engine.dispose()


@pytest.fixture
def db_session_factory(
    db_engine: Engine,
) -> Iterator[sessionmaker[Session]]:
    with db_engine.begin() as connection:
        connection.execute(delete(ConsumerEventState))

    yield sessionmaker(
        bind=db_engine,
        expire_on_commit=False,
    )
