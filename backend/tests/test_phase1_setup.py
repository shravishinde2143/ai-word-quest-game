"""Phase 1 checks: app boots, config is sane, schema + constraints exist, seed data is valid."""

import json
import uuid
from datetime import date

import pytest
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings, get_settings
from app.database.init_db import SEED_FILE, normalise_word, seed_vocabulary
from app.database.session import engine
from app.models import DailyChallenge, Difficulty, Game, GameMode, Vocabulary


# ---------- API ----------

def test_root(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["docs"] == "/docs"


def test_health_reports_db_and_vocabulary(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["vocabulary_words"] > 0
    assert body["gemini_configured"] is False
    assert "gemini_api_key" not in json.dumps(body).lower()


def test_config_lists_all_word_lengths(client):
    body = client.get("/api/config").json()
    assert body["supported_word_lengths"] == [4, 5, 6, 7, 8, 9, 10]
    assert body["default_word_length"] == 5
    assert body["max_attempts"] == 6
    assert body["difficulties"] == ["beginner", "intermediate", "advanced"]


def test_unknown_route_uses_structured_error(client):
    r = client.get("/api/does-not-exist")
    assert r.status_code == 404
    assert r.json() == {"success": False, "error": {"code": "not_found", "message": "Not Found"}}


def test_cors_allows_expo_web_origin(client):
    r = client.options("/api/health", headers={
        "Origin": "http://localhost:8081", "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:8081"


# ---------- Settings ----------

def test_settings_reject_bad_length_range():
    with pytest.raises(ValueError):
        Settings(min_word_length=8, max_word_length=5, default_word_length=6)


def test_gemini_key_not_in_repr():
    s = Settings(gemini_api_key="super-secret")
    assert "super-secret" not in repr(s)
    assert s.gemini_configured


def test_api_prefix_normalised():
    assert Settings(api_prefix="api/").api_prefix == "/api"


# ---------- Database ----------

def test_all_tables_created(db):
    tables = set(inspect(engine).get_table_names())
    assert {"vocabulary", "games", "user_statistics", "daily_challenges"} <= tables


def test_seed_covers_every_length_and_difficulty(db):
    settings = get_settings()
    lengths = set(db.scalars(select(Vocabulary.word_length)).all())
    assert lengths == set(settings.supported_word_lengths)
    diffs = set(db.scalars(select(Vocabulary.difficulty)).all())
    assert diffs == set(Difficulty)


def test_seed_entries_are_complete_and_consistent():
    entries = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    words = [e["word"].upper() for e in entries]
    assert len(words) == len(set(words)), "duplicate words in seed file"
    for e in entries:
        for field in ("word", "category", "difficulty", "definition", "hint", "example_sentence"):
            assert e.get(field), f"{e.get('word')} missing {field}"
        assert e["word"].isalpha() and e["word"].isupper()
        # A hint must never spell out the answer.
        assert e["word"].lower() not in e["hint"].lower(), f"hint reveals {e['word']}"


def test_seeding_is_idempotent(db):
    before = db.scalar(select(func.count()).select_from(Vocabulary))
    assert seed_vocabulary(db) == 0
    assert db.scalar(select(func.count()).select_from(Vocabulary)) == before


def test_vocabulary_word_is_unique(db):
    db.add(Vocabulary(word="TOKEN", word_length=5, category="LLM", difficulty=Difficulty.INTERMEDIATE,
                      definition="d", hint="h", example_sentence="e", approved=True))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_daily_challenge_config_is_unique(db):
    word = db.scalar(select(Vocabulary).where(Vocabulary.word == "TOKEN"))
    today = date(2026, 12, 18)
    db.add(DailyChallenge(challenge_date=today, difficulty=Difficulty.INTERMEDIATE,
                          word_length=5, vocabulary_word_id=word.id))
    db.commit()
    db.add(DailyChallenge(challenge_date=today, difficulty=Difficulty.INTERMEDIATE,
                          word_length=5, vocabulary_word_id=word.id))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_player_gets_one_game_per_daily_challenge_but_unlimited_games_are_free(db):
    word = db.scalar(select(Vocabulary).where(Vocabulary.word == "TOKEN"))
    challenge = DailyChallenge(challenge_date=date(2026, 12, 18), difficulty=Difficulty.INTERMEDIATE,
                               word_length=5, vocabulary_word_id=word.id)
    db.add(challenge)
    db.commit()

    def game(mode, daily_id=None):
        return Game(id=str(uuid.uuid4()), anonymous_session_id="anon-1", game_mode=mode,
                    difficulty=Difficulty.INTERMEDIATE, word_length=5, vocabulary_word_id=word.id,
                    daily_challenge_id=daily_id, game_date=date(2026, 12, 18), guesses=[])

    # Unlimited games never collide.
    db.add_all([game(GameMode.UNLIMITED), game(GameMode.UNLIMITED)])
    db.commit()

    db.add(game(GameMode.DAILY, challenge.id))
    db.commit()
    db.add(game(GameMode.DAILY, challenge.id))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_game_requires_a_player(db):
    word = db.scalar(select(Vocabulary).limit(1))
    db.add(Game(id=str(uuid.uuid4()), game_mode=GameMode.UNLIMITED, difficulty=word.difficulty,
                word_length=word.word_length, vocabulary_word_id=word.id,
                game_date=date(2026, 12, 18), guesses=[]))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


@pytest.mark.parametrize("raw,expected", [(" token ", "TOKEN"), ("Embed", "EMBED")])
def test_normalise_word(raw, expected):
    assert normalise_word(raw) == expected


@pytest.mark.parametrize("raw", ["GPT-4", "ÉLAN", "TWO WORDS", ""])
def test_normalise_word_rejects_non_letters(raw):
    with pytest.raises(ValueError):
        normalise_word(raw)
