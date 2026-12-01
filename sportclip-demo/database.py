from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

engine = create_engine(
    "sqlite:///./data/sportclip.db",
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def migrate():
    with engine.begin() as conn:
        cols = [row[1] for row in conn.execute(text("PRAGMA table_info(venues)")).fetchall()]
        if cols and "session_minutes" not in cols:
            conn.execute(text("ALTER TABLE venues ADD COLUMN session_minutes INTEGER DEFAULT 90"))
        if cols:
            conn.execute(text("UPDATE venues SET session_minutes = 90 WHERE session_minutes IS NULL"))
