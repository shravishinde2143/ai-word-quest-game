"""Phase 2: the seed vocabulary must be large, balanced and clean."""

import json
from collections import Counter

import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.database.init_db import SEED_FILE
from app.models import Category, Difficulty, Vocabulary

MIN_TOTAL_WORDS = 300
MIN_WORDS_PER_CELL = 10  # per (word length, difficulty)
REQUIRED_FIELDS = ("word", "category", "difficulty", "definition", "hint", "example_sentence")

ENTRIES = json.loads(SEED_FILE.read_text(encoding="utf-8"))


def test_dataset_size():
    assert len(ENTRIES) >= MIN_TOTAL_WORDS


@pytest.mark.parametrize("difficulty", [d.value for d in Difficulty])
@pytest.mark.parametrize("length", get_settings().supported_word_lengths)
def test_every_length_and_difficulty_has_enough_words(length, difficulty):
    count = sum(1 for e in ENTRIES if len(e["word"]) == length and e["difficulty"] == difficulty)
    assert count >= MIN_WORDS_PER_CELL, f"only {count} {difficulty} words of length {length}"


def test_words_are_unique_uppercase_a_to_z():
    words = [e["word"] for e in ENTRIES]
    duplicates = [w for w, n in Counter(words).items() if n > 1]
    assert not duplicates
    bad = [w for w in words if not (w.isascii() and w.isalpha() and w.isupper())]
    assert not bad


def test_every_entry_is_complete_and_uses_known_enums():
    categories = {c.value for c in Category}
    difficulties = {d.value for d in Difficulty}
    for e in ENTRIES:
        for field in REQUIRED_FIELDS:
            assert isinstance(e.get(field), str) and e[field].strip(), f"{e.get('word')}: {field}"
        assert e["category"] in categories, f"{e['word']}: category {e['category']}"
        assert e["difficulty"] in difficulties, f"{e['word']}: difficulty {e['difficulty']}"


def test_hints_never_contain_the_word():
    leaks = [e["word"] for e in ENTRIES if e["word"].lower() in e["hint"].lower()]
    assert not leaks, f"hints reveal: {leaks}"


def test_all_seed_words_are_loaded_and_approved(db):
    assert db.scalar(select(func.count()).select_from(Vocabulary)
                     .where(Vocabulary.approved.is_(True))) == len(ENTRIES)
