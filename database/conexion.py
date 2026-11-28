from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from config.settings import settings

DATABASE_URL = settings.database_url

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    hide_parameters=True
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)


class Base(DeclarativeBase):
    pass


def obtener_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
