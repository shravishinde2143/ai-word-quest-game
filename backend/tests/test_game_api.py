"""Phase 2: /api/game/start, /api/game/guess, /api/game/status."""

import json

import pytest
from sqlalchemy import select, update

from app.core.config import get_settings
from app.models import Difficulty, Game, Vocabulary

SESSION = "test-session-0001"
OTHER_SESSION = "test-session-0002"
LENGTHS = get_settings().supported_word_lengths
DIFFICULTIES = [d.value for d in Difficulty]


# ---------- helpers ----------

def start(client, **overrides):
    body = {"mode": "unlimited", "difficulty": "beginner", "word_length": 5,
            "anonymous_session_id": SESSION, **overrides}
    return client.post("/api/game/start", json=body)


def guess(client, game_id, word, session=SESSION):
    return client.post("/api/game/guess",
                       json={"game_id": game_id, "anonymous_session_id": session, "guess": word})


def status(client, game_id, session=SESSION):
    return client.get("/api/game/status",
                      params={"game_id": game_id, "anonymous_session_id": session})


def answer_of(db, game_id) -> Vocabulary:
    db.expire_all()
    return db.get(Game, game_id).vocabulary_word


def other_words(db, length, exclude, n):
    """n approved words of this length that are not `exclude`, so they are wrong but valid."""
    return list(db.scalars(select(Vocabulary.word)
                           .where(Vocabulary.word_length == length, Vocabulary.approved.is_(True),
                                  Vocabulary.word != exclude)
                           .order_by(Vocabulary.word).limit(n)))


def force_answer(db, game_id, word):
    vocab_id = db.scalar(select(Vocabulary.id).where(Vocabulary.word == word))
    db.execute(update(Game).where(Game.id == game_id).values(vocabulary_word_id=vocab_id))
    db.commit()


def error_code(response):
    return response.json()["error"]["code"]


# ---------- start ----------

def test_start_returns_a_fresh_board_without_the_answer(client):
    r = start(client, word_length=7, difficulty="intermediate")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "in_progress"
    assert body["word_length"] == 7
    assert body["difficulty"] == "intermediate"
    assert body["mode"] == "unlimited"
    assert body["max_attempts"] == 6
    assert body["attempts_used"] == 0 and body["attempts_remaining"] == 6
    assert body["guesses"] == []
    assert body["answer"] is None


def test_start_defaults_to_server_word_length(client):
    r = client.post("/api/game/start", json={"anonymous_session_id": SESSION})
    assert r.status_code == 200
    assert r.json()["word_length"] == get_settings().default_word_length


@pytest.mark.parametrize("length", LENGTHS)
def test_every_length_can_be_played_and_won(client, db, length):
    game = start(client, word_length=length).json()
    answer = answer_of(db, game["game_id"])
    assert answer.word_length == length == len(answer.word)

    r = guess(client, game["game_id"], answer.word)
    assert r.status_code == 200
    assert r.json()["status"] == "won"
    assert r.json()["guesses"][0]["result"] == ["correct"] * length


@pytest.mark.parametrize("difficulty", DIFFICULTIES)
@pytest.mark.parametrize("length", [4, 7, 10])
def test_answers_match_requested_difficulty_and_length(client, db, difficulty, length):
    for _ in range(8):
        game = start(client, word_length=length, difficulty=difficulty).json()
        answer = answer_of(db, game["game_id"])
        assert answer.difficulty.value == difficulty
        assert answer.word_length == length
        assert answer.approved


@pytest.mark.parametrize("length", [3, 11, 0])
def test_unsupported_word_length_is_rejected(client, length):
    r = start(client, word_length=length)
    assert r.status_code == 422
    assert error_code(r) == "unsupported_word_length"


def test_unknown_difficulty_is_a_validation_error(client):
    r = start(client, difficulty="expert")
    assert r.status_code == 422
    assert error_code(r) == "validation_error"


def test_session_id_is_required_and_validated(client):
    assert client.post("/api/game/start", json={"word_length": 5}).status_code == 422
    assert start(client, anonymous_session_id="bad id!").status_code == 422


def test_insufficient_vocabulary_returns_clear_error(client, db):
    db.execute(update(Vocabulary)
               .where(Vocabulary.word_length == 6, Vocabulary.difficulty == Difficulty.ADVANCED)
               .values(approved=False))
    db.commit()
    r = start(client, word_length=6, difficulty="advanced")
    assert r.status_code == 422
    body = r.json()["error"]
    assert body["code"] == "insufficient_vocabulary"
    assert "advanced" in body["message"] and "6 letters" in body["message"]
    # other combinations keep working
    assert start(client, word_length=6, difficulty="beginner").status_code == 200


def test_unlimited_avoids_recently_played_words(client, db):
    pool = db.scalars(select(Vocabulary.word).where(
        Vocabulary.word_length == 4, Vocabulary.difficulty == Difficulty.BEGINNER,
        Vocabulary.approved.is_(True))).all()
    played = [answer_of(db, start(client, word_length=4).json()["game_id"]).word
              for _ in range(len(pool))]
    assert sorted(played) == sorted(pool), "every word should be used once before any repeat"

    # Pool exhausted: the next game reuses the word played longest ago, not a recent one.
    nxt = answer_of(db, start(client, word_length=4).json()["game_id"]).word
    assert nxt == played[0]

    # Another player is unaffected by this player's history.
    other = answer_of(db, start(client, word_length=4,
                                anonymous_session_id=OTHER_SESSION).json()["game_id"]).word
    assert other in pool


def test_daily_is_shared_and_resumable(client, db):
    first = start(client, mode="daily", word_length=6).json()
    again = start(client, mode="daily", word_length=6).json()
    assert first["game_id"] == again["game_id"], "starting the daily again resumes it"
    assert first["mode"] == "daily"

    other = start(client, mode="daily", word_length=6, anonymous_session_id=OTHER_SESSION).json()
    assert other["game_id"] != first["game_id"]
    assert answer_of(db, other["game_id"]).word == answer_of(db, first["game_id"]).word


# ---------- guessing ----------

def test_correct_guess_wins_and_reveals_answer(client, db):
    game = start(client).json()
    answer = answer_of(db, game["game_id"])
    body = guess(client, game["game_id"], answer.word).json()
    assert body["status"] == "won"
    assert body["attempts_used"] == 1
    assert body["answer"]["word"] == answer.word
    assert body["answer"]["definition"] == answer.definition


def test_incorrect_guess_uses_an_attempt(client, db):
    game = start(client).json()
    answer = answer_of(db, game["game_id"]).word
    wrong = other_words(db, 5, answer, 1)[0]
    body = guess(client, game["game_id"], wrong).json()
    assert body["status"] == "in_progress"
    assert body["attempts_used"] == 1 and body["attempts_remaining"] == 5
    wrong_vocab = db.scalar(select(Vocabulary).where(Vocabulary.word == wrong))
    assert body["guesses"] == [{"guess": wrong, "result": body["guesses"][0]["result"],
                                "category": wrong_vocab.category,
                                "definition": wrong_vocab.definition}]
    assert len(body["guesses"][0]["result"]) == 5
    assert body["answer"] is None


def test_duplicate_letters_through_the_api(client, db):
    game = start(client).json()
    force_answer(db, game["game_id"], "MODEL")
    body = guess(client, game["game_id"], "LLAMA").json()
    assert body["guesses"][0]["result"] == ["present", "absent", "absent", "present", "absent"]


def test_guess_is_normalised(client, db):
    game = start(client).json()
    force_answer(db, game["game_id"], "MODEL")
    body = guess(client, game["game_id"], "  llama ").json()
    assert body["guesses"][0]["guess"] == "LLAMA"


@pytest.mark.parametrize("bad,code", [
    ("ZQXJV", "not_in_word_list"),   # right length, letters only, not an approved term
    ("TOKENS", "wrong_length"),
    ("DATA", "wrong_length"),
    ("TOK3N", "invalid_characters"),
    ("TÖKEN", "invalid_characters"),
])
def test_rejected_guesses_do_not_use_an_attempt(client, bad, code):
    game = start(client).json()
    r = guess(client, game["game_id"], bad)
    assert r.status_code == 422
    assert error_code(r) == code
    assert r.json()["error"]["message"]
    assert status(client, game["game_id"]).json()["attempts_used"] == 0


def test_wrong_length_message_is_informative(client):
    game = start(client, word_length=8).json()
    r = guess(client, game["game_id"], "TOKEN")
    assert r.json()["error"]["details"] == {"expected": 8, "received": 5}
    assert "8" in r.json()["error"]["message"]


def test_repeated_guess_is_rejected_without_using_an_attempt(client, db):
    game = start(client).json()
    answer = answer_of(db, game["game_id"]).word
    wrong = other_words(db, 5, answer, 1)[0]
    guess(client, game["game_id"], wrong)
    r = guess(client, game["game_id"], wrong)
    assert r.status_code == 422 and error_code(r) == "already_guessed"
    assert status(client, game["game_id"]).json()["attempts_used"] == 1


def test_unapproved_word_is_not_a_valid_guess(client, db):
    game = start(client).json()
    answer = answer_of(db, game["game_id"]).word
    wrong = other_words(db, 5, answer, 1)[0]
    db.execute(update(Vocabulary).where(Vocabulary.word == wrong).values(approved=False))
    db.commit()
    r = guess(client, game["game_id"], wrong)
    assert r.status_code == 422 and error_code(r) == "not_in_word_list"


def test_six_wrong_guesses_lose_and_seventh_is_refused(client, db):
    game = start(client, word_length=6).json()
    answer = answer_of(db, game["game_id"]).word
    wrongs = other_words(db, 6, answer, 7)
    for i, word in enumerate(wrongs[:6], start=1):
        body = guess(client, game["game_id"], word).json()
        assert body["attempts_used"] == i
        if i < 6:
            assert body["status"] == "in_progress" and body["answer"] is None
    assert body["status"] == "lost"
    assert body["attempts_remaining"] == 0
    assert body["answer"]["word"] == answer

    r = guess(client, game["game_id"], wrongs[6])
    assert r.status_code == 409 and error_code(r) == "game_over"
    assert status(client, game["game_id"]).json()["attempts_used"] == 6


def test_win_on_the_last_attempt(client, db):
    game = start(client).json()
    answer = answer_of(db, game["game_id"]).word
    for word in other_words(db, 5, answer, 5):
        guess(client, game["game_id"], word)
    body = guess(client, game["game_id"], answer).json()
    assert body["status"] == "won" and body["attempts_used"] == 6


def test_no_guesses_after_a_win(client, db):
    game = start(client).json()
    answer = answer_of(db, game["game_id"]).word
    guess(client, game["game_id"], answer)
    r = guess(client, game["game_id"], other_words(db, 5, answer, 1)[0])
    assert r.status_code == 409 and error_code(r) == "game_over"


# ---------- status & ownership ----------

def test_status_reflects_guesses(client, db):
    game = start(client).json()
    answer = answer_of(db, game["game_id"]).word
    wrong = other_words(db, 5, answer, 1)[0]
    guessed = guess(client, game["game_id"], wrong).json()
    current = status(client, game["game_id"]).json()
    # The running timer may tick between the two requests; everything else is identical.
    assert current.pop("elapsed_seconds") - guessed.pop("elapsed_seconds") in (0, 1)
    assert current == guessed


def test_unknown_game_is_404(client):
    r = status(client, "00000000-0000-4000-8000-000000000000")
    assert r.status_code == 404 and error_code(r) == "game_not_found"


def test_another_players_game_looks_missing(client, db):
    game = start(client).json()
    assert status(client, game["game_id"], session=OTHER_SESSION).status_code == 404
    answer = answer_of(db, game["game_id"]).word
    assert guess(client, game["game_id"], answer, session=OTHER_SESSION).status_code == 404


# ---------- answer secrecy ----------

@pytest.mark.parametrize("difficulty", DIFFICULTIES)
@pytest.mark.parametrize("length", LENGTHS)
def test_answer_never_sent_while_in_progress(client, db, length, difficulty):
    for mode in ("unlimited", "daily"):
        responses = [start(client, mode=mode, word_length=length, difficulty=difficulty)]
        game_id = responses[0].json()["game_id"]
        answer = answer_of(db, game_id).word
        for wrong in other_words(db, length, answer, 3):
            responses.append(guess(client, game_id, wrong))
            responses.append(status(client, game_id))
        responses.append(guess(client, game_id, "Q" * length))  # rejected guess
        responses.append(client.post("/api/game/hint", json={
            "game_id": game_id, "anonymous_session_id": SESSION}))
        responses.append(start(client, mode=mode, word_length=length, difficulty=difficulty))

        for r in responses:
            text = _without_guess_meanings(db, r)
            # Words are stored upper-case; apart from guess meanings (removed above) and
            # hints (which never contain their word), every other field is lower-case or a
            # UUID, so a case-sensitive search is exact.
            assert answer not in text, f"{mode} answer leaked in {r.request.url}"
            assert "vocabulary_word_id" not in r.text
            if r.status_code == 200:
                assert r.json()["status"] == "in_progress"
                assert r.json()["answer"] is None


def _without_guess_meanings(db, response) -> str:
    """Response text minus each guess's meaning, after proving every meaning is exactly the
    guessed word's own stored definition, so it depends on the guess and never on the
    answer. (A meaning may mention another term: HTTPS's mentions HTTP.)"""
    if response.status_code != 200:
        return response.text
    body = response.json()
    for g in body["guesses"]:
        vocab = db.scalar(select(Vocabulary).where(Vocabulary.word == g["guess"]))
        assert g.pop("definition") == vocab.definition
        assert g.pop("category") == vocab.category
    return json.dumps(body)
