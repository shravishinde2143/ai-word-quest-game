"""Create tables and load the starter vocabulary.

Run manually with:  python -m app.database.init_db
"""

import json
import logging
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app import models  # noqa: F401  (registers every model on Base.metadata)
from app.database.session import Base, SessionLocal, engine as default_engine
from app.models.enums import Difficulty
from app.models.vocabulary import Vocabulary

logger = logging.getLogger("ai_word_quest")

SEED_FILE = Path(__file__).resolve().parent.parent / "data" / "seed_vocabulary.json"


def create_tables(engine: Engine = default_engine) -> None:
    Base.metadata.create_all(bind=engine)


def normalise_word(raw: str) -> str:
    """Upper-case and strip a word; only A–Z letters are allowed on the board."""
    word = raw.strip().upper()
    if not word.isascii() or not word.isalpha():
        raise ValueError(f"Word '{raw}' must contain only letters A-Z")
    return word


def seed_vocabulary(db: Session, seed_file: Path = SEED_FILE) -> int:
    """Insert seed words that are not already present. Returns the number inserted."""
    entries = json.loads(seed_file.read_text(encoding="utf-8"))
    existing = set(db.scalars(select(Vocabulary.word)).all())
    inserted = 0
    for entry in entries:
        word = normalise_word(entry["word"])
        if word in existing:
            continue
        db.add(Vocabulary(
            word=word,
            word_length=len(word),
            category=entry["category"],
            difficulty=Difficulty(entry["difficulty"]),
            definition=entry["definition"],
            hint=entry["hint"],
            example_sentence=entry["example_sentence"],
            approved=entry.get("approved", True),
        ))
        existing.add(word)
        inserted += 1
    db.commit()
    return inserted


def init_db(seed: bool = True, engine: Engine = default_engine) -> None:
    """Create tables and, if `seed`, insert any seed words missing from the database.

    Seeding is idempotent (existing words are skipped and never modified), so an expanded
    seed file also reaches databases created from an older, smaller one.
    """
    create_tables(engine)
    if not seed:
        return
    with Session(bind=engine, autoflush=False, expire_on_commit=False) as db:
        inserted = seed_vocabulary(db)
        if inserted:
            logger.info("Seeded %d vocabulary words", inserted)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    init_db(seed=True)
    with SessionLocal() as session:
        total = session.scalar(select(func.count()).select_from(Vocabulary))
    print(f"Database ready. Vocabulary words: {total}")
