from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config import settings

engine = create_engine(settings.database_url, echo=settings.database_echo)


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
