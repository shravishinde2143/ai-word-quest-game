"""Guess meanings, the solve timer, and the one AI hint per game."""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select, update

from app.core.config import Settings, get_settings
from app.main import app
from app.models import Game, Vocabulary
from app.services import hint_service

from tests.test_game_api import (OTHER_SESSION, SESSION, answer_of, error_code, force_answer,
                                 guess, other_words, start, status)

FAKE_KEY = "test-gemini-key-not-real"


def hint(client, game_id, session=SESSION):
    return client.post("/api/game/hint",
                       json={"game_id": game_id, "anonymous_session_id": session})


@pytest.fixture
def gemini(monkeypatch):
    """Pretend Gemini is configured; `calls` records prompts, `reply` sets the answer."""
    state = {"reply": "", "calls": []}

    def fake_ask(prompt, settings):
        state["calls"].append(prompt)
        if isinstance(state["reply"], Exception):
            raise state["reply"]
        return state["reply"]

    monkeypatch.setattr(hint_service, "ask_gemini", fake_ask)
    app.dependency_overrides[get_settings] = lambda: Settings(gemini_api_key=FAKE_KEY)
    yield state
    app.dependency_overrides.pop(get_settings, None)


# ---------- meanings of guessed words ----------

def test_each_guess_comes_with_its_meaning(client, db):
    game = start(client).json()
    force_answer(db, game["game_id"], "MODEL")
    body = guess(client, game["game_id"], "LLAMA").json()
    llama = db.scalar(select(Vocabulary).where(Vocabulary.word == "LLAMA"))
    assert body["guesses"][0]["definition"] == llama.definition
    assert body["guesses"][0]["category"] == llama.category
    # Still there on reload, for every guess.
    body = guess(client, game["game_id"], "TOKEN").json()
    assert [g["guess"] for g in body["guesses"]] == ["LLAMA", "TOKEN"]
    assert all(g["definition"] for g in status(client, game["game_id"]).json()["guesses"])


def test_rejected_guess_has_no_meaning_and_no_attempt(client):
    game = start(client).json()
    r = guess(client, game["game_id"], "ZQXJV")
    assert r.status_code == 422 and error_code(r) == "not_in_word_list"
    assert status(client, game["game_id"]).json()["guesses"] == []


# ---------- timer ----------

def test_timer_runs_while_playing(client, db):
    game = start(client).json()
    assert game["elapsed_seconds"] in (0, 1)
    assert game["completed_at"] is None
    started = datetime.fromisoformat(game["started_at"])
    assert abs((datetime.now(timezone.utc) - started).total_seconds()) < 5

    _shift_start(db, game["game_id"], seconds=75)
    assert status(client, game["game_id"]).json()["elapsed_seconds"] in (75, 76)


def test_timer_stops_when_the_game_is_won(client, db):
    game = start(client).json()
    answer = answer_of(db, game["game_id"]).word
    _shift_start(db, game["game_id"], seconds=90)
    won = guess(client, game["game_id"], answer).json()
    assert won["status"] == "won"
    assert won["completed_at"] is not None
    assert won["elapsed_seconds"] in (90, 91)

    _shift_start(db, game["game_id"], seconds=500)  # time passing after the end changes nothing
    db.execute(update(Game).where(Game.id == game["game_id"])
               .values(completed_at=datetime.now(timezone.utc) - timedelta(seconds=410)))
    db.commit()
    assert status(client, game["game_id"]).json()["elapsed_seconds"] in (90, 91)


def test_timer_stops_when_the_game_is_lost(client, db):
    game = start(client, word_length=6).json()
    answer = answer_of(db, game["game_id"]).word
    _shift_start(db, game["game_id"], seconds=200)
    for word in other_words(db, 6, answer, 6):
        body = guess(client, game["game_id"], word).json()
    assert body["status"] == "lost" and body["elapsed_seconds"] in (200, 201)


def _shift_start(db, game_id, seconds):
    db.execute(update(Game).where(Game.id == game_id).values(
        created_at=datetime.now(timezone.utc) - timedelta(seconds=seconds)))
    db.commit()


# ---------- hint (no Gemini key: stored hint) ----------

def test_one_hint_per_game_by_default():
    assert get_settings().max_hints_per_game == 1


def test_hint_without_key_uses_the_stored_hint(client, db):
    game = start(client).json()
    assert game["hints_used"] == 0 and game["hints_remaining"] == 1 and game["hints"] == []
    vocab = answer_of(db, game["game_id"])

    body = hint(client, game["game_id"]).json()
    assert body["hints"] == [{"text": vocab.hint, "source": "dataset"}]
    assert body["hints_used"] == 1 and body["hints_remaining"] == 0
    assert body["attempts_used"] == 0, "a hint does not cost a guess"
    assert body["answer"] is None
    assert status(client, game["game_id"]).json()["hints"] == body["hints"]  # persisted


def test_second_hint_is_refused(client):
    game = start(client).json()
    hint(client, game["game_id"])
    r = hint(client, game["game_id"])
    assert r.status_code == 409 and error_code(r) == "no_hints_left"
    assert len(status(client, game["game_id"]).json()["hints"]) == 1


def test_no_hint_after_the_game_ends(client, db):
    game = start(client).json()
    guess(client, game["game_id"], answer_of(db, game["game_id"]).word)
    r = hint(client, game["game_id"])
    assert r.status_code == 409 and error_code(r) == "game_over"


def test_hint_for_someone_elses_game_looks_missing(client):
    game = start(client).json()
    r = hint(client, game["game_id"], session=OTHER_SESSION)
    assert r.status_code == 404 and error_code(r) == "game_not_found"


# ---------- hint (Gemini configured, faked: no network) ----------

def test_ai_hint_is_used_and_cleaned(client, db, gemini):
    gemini["reply"] = '  Hint: "It turns raw numbers into probabilities."  '
    game = start(client).json()
    force_answer(db, game["game_id"], "MODEL")
    guess(client, game["game_id"], "LLAMA")
    body = hint(client, game["game_id"]).json()
    assert body["hints"] == [{"text": "It turns raw numbers into probabilities.", "source": "ai"}]
    prompt = gemini["calls"][0]
    assert "MODEL" in prompt and "LLAMA" in prompt  # Gemini is told the word and the tries


@pytest.mark.parametrize("reply", [
    "Think of a trained MODEL.",          # contains the word
    "Starts with m-o-d-e-l, obviously.",  # spelled out
    "Remodelling is a clue.",             # hidden inside another word
    "",                                   # empty
    "x" * 500,                            # too long
])
def test_unsafe_ai_hint_falls_back_to_the_stored_hint(client, db, gemini, reply):
    gemini["reply"] = reply
    game = start(client).json()
    force_answer(db, game["game_id"], "MODEL")
    body = hint(client, game["game_id"]).json()
    stored = db.scalar(select(Vocabulary.hint).where(Vocabulary.word == "MODEL"))
    assert body["hints"] == [{"text": stored, "source": "dataset"}]


def test_gemini_error_falls_back_to_the_stored_hint(client, db, gemini):
    gemini["reply"] = TimeoutError("Gemini took too long")
    game = start(client).json()
    body = hint(client, game["game_id"]).json()
    assert body["hints"][0]["source"] == "dataset"
    assert body["hints"][0]["text"] == answer_of(db, game["game_id"]).hint


def test_api_key_is_never_sent_to_the_client(client, db, gemini):
    gemini["reply"] = "A safe clue."
    game = start(client).json()
    responses = [hint(client, game["game_id"]), status(client, game["game_id"]),
                 client.get("/api/health"), client.get("/api/config")]
    for r in responses:
        assert FAKE_KEY not in r.text


@pytest.mark.parametrize("text,word,leaks", [
    ("A token is a unit of text", "TOKEN", True),
    ("t o k e n", "TOKEN", True),
    ("T-O-K-E-N", "TOKEN", True),
    ("Tokenizers split text", "TOKEN", True),
    ("A small unit of text a model reads", "TOKEN", False),
    ("Take one key every night", "TOKEN", False),  # letters spread over words isn't spelling
])
def test_reveals_word(text, word, leaks):
    assert hint_service.reveals_word(text, word) is leaks
