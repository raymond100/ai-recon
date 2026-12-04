from collections.abc import Generator
from uuid import UUID

from fastapi import HTTPException, Request, status
from sqlalchemy.orm import Session, sessionmaker


def get_db_session(request: Request) -> Generator[Session, None, None]:
    session_factory: sessionmaker[Session] = request.app.state.session_factory

    with session_factory() as session:
        yield session


def get_tenant_id() -> UUID:
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required",
    )
