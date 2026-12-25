"""Game rules: starting games, picking answers, validating and scoring guesses.

Guess validity is decided only by the approved vocabulary in the database, never by Gemini
(Gemini only writes hint text; see hint_service).
The answer stays on the server; `to_state` reveals it only once a game is won or lost.
"""

import hashlib
import random
import uuid
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import and_, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError, ConflictError, NotFoundError
from app.models import (DailyChallenge, Difficulty, Game, GameHint, GameMode, GameStatus,
                        Vocabulary)
from app.schemas.game import GameStateResponse, GuessResult, HintInfo, RevealedAnswer
from app.services.hint_service import make_hint
from app.services.word_engine import LetterState, evaluate_guess, is_solved

UNPROCESSABLE = 422

# Unlimited mode won't reuse any of the player's last N answers for the same length and
# difficulty while unplayed words remain.
RECENT_ANSWER_WINDOW = 50


def utc_today() -> date:
    return datetime.now(timezone.utc).date()


# ---------- Starting a game ----------

def start_game(db: Session, settings: Settings, *, mode: GameMode, difficulty: Difficulty,
               word_length: int | None, anonymous_session_id: str,
               rng: random.Random | None = None) -> Game:
    length = settings.default_word_length if word_length is None else word_length
    if length not in settings.supported_word_lengths:
        raise AppError(
            f"Word length {length} isn't supported. Choose between "
            f"{settings.min_word_length} and {settings.max_word_length} letters.",
            code="unsupported_word_length", status_code=UNPROCESSABLE,
            details={"word_length": length, "supported": settings.supported_word_lengths})

    candidate_ids = _candidate_ids(db, length, difficulty)
    if not candidate_ids:
        raise AppError(
            f"There are no approved {difficulty.value} words with {length} letters yet. "
            "Try another difficulty or word length.",
            code="insufficient_vocabulary", status_code=UNPROCESSABLE,
            details={"word_length": length, "difficulty": difficulty.value, "available": 0})

    if mode is GameMode.DAILY:
        return _start_daily(db, difficulty, length, candidate_ids, anonymous_session_id)

    word_id = _pick_unlimited_word(db, candidate_ids, anonymous_session_id, length, difficulty,
                                   rng or random.SystemRandom())
    game = _new_game(db, GameMode.UNLIMITED, difficulty, length, word_id, anonymous_session_id)
    db.add(game)
    db.commit()
    return game


def _candidate_ids(db: Session, length: int, difficulty: Difficulty) -> list[int]:
    return list(db.scalars(
        select(Vocabulary.id)
        .where(Vocabulary.approved.is_(True), Vocabulary.word_length == length,
               Vocabulary.difficulty == difficulty)
        .order_by(Vocabulary.id)
    ).all())


def _pick_unlimited_word(db: Session, candidate_ids: list[int], session_id: str, length: int,
                         difficulty: Difficulty, rng: random.Random) -> int:
    """Random unplayed word; once every candidate was played recently, the least recent one."""
    recent = list(db.scalars(
        select(Game.vocabulary_word_id)
        .where(Game.anonymous_session_id == session_id, Game.word_length == length,
               Game.difficulty == difficulty)
        .order_by(Game.created_at.desc())
        .limit(RECENT_ANSWER_WINDOW)
    ).all())
    recent_set = set(recent)
    fresh = [i for i in candidate_ids if i not in recent_set]
    if fresh:
        return rng.choice(fresh)
    # All candidates were played recently: reuse the one played longest ago.
    for word_id in reversed(recent):
        if word_id in candidate_ids:
            return word_id
    return rng.choice(candidate_ids)  # pragma: no cover - unreachable, candidates ⊆ recent


def _start_daily(db: Session, difficulty: Difficulty, length: int, candidate_ids: list[int],
                 session_id: str) -> Game:
    """Same answer for everyone per (UTC date, difficulty, length); one game per player.
    Starting again returns the player's existing daily game instead of a new puzzle."""
    today = utc_today()
    challenge = _get_or_create_daily(db, today, difficulty, length, candidate_ids)

    existing = db.scalar(select(Game).where(Game.anonymous_session_id == session_id,
                                            Game.daily_challenge_id == challenge.id))
    if existing:
        return existing

    game = _new_game(db, GameMode.DAILY, difficulty, length, challenge.vocabulary_word_id,
                     session_id)
    game.daily_challenge_id = challenge.id
    db.add(game)
    try:
        db.commit()
    except IntegrityError:  # the same player started twice concurrently
        db.rollback()
        existing = db.scalar(select(Game).where(Game.anonymous_session_id == session_id,
                                                Game.daily_challenge_id == challenge.id))
        if existing is None:
            raise
        return existing
    return game


def _get_or_create_daily(db: Session, day: date, difficulty: Difficulty, length: int,
                         candidate_ids: list[int]) -> DailyChallenge:
    where = and_(DailyChallenge.challenge_date == day, DailyChallenge.difficulty == difficulty,
                 DailyChallenge.word_length == length)
    challenge = db.scalar(select(DailyChallenge).where(where))
    if challenge:
        return challenge
    # Deterministic choice so every server instance agrees even before the row exists.
    digest = hashlib.sha256(f"{day.isoformat()}:{difficulty.value}:{length}".encode()).hexdigest()
    word_id = candidate_ids[int(digest, 16) % len(candidate_ids)]
    challenge = DailyChallenge(challenge_date=day, difficulty=difficulty, word_length=length,
                               vocabulary_word_id=word_id)
    db.add(challenge)
    try:
        db.commit()
    except IntegrityError:  # created concurrently by another request
        db.rollback()
        challenge = db.scalar(select(DailyChallenge).where(where))
        if challenge is None:
            raise
    return challenge


def _new_game(db: Session, mode: GameMode, difficulty: Difficulty, length: int, word_id: int,
              session_id: str) -> Game:
    return Game(id=str(uuid.uuid4()), anonymous_session_id=session_id, game_mode=mode,
                difficulty=difficulty, word_length=length, vocabulary_word_id=word_id,
                guesses=[], attempts=0, hints_used=0, status=GameStatus.IN_PROGRESS,
                game_date=utc_today(), created_at=_next_created_at(db, session_id))


def _as_utc(value: datetime) -> datetime:
    # SQLite hands back naive datetimes, PostgreSQL aware ones; both are stored as UTC.
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _next_created_at(db: Session, session_id: str) -> datetime:
    """Strictly increasing per player, so 'most recent game' is well defined even when the
    system clock is coarse (about 15 ms on Windows with Python 3.12)."""
    now = datetime.now(timezone.utc)
    last = db.scalar(select(func.max(Game.created_at))
                     .where(Game.anonymous_session_id == session_id))
    if last is not None and now <= _as_utc(last):
        now = _as_utc(last) + timedelta(microseconds=1)
    return now


# ---------- Playing ----------

def get_game(db: Session, game_id: str, anonymous_session_id: str, *,
             for_update: bool = False) -> Game:
    """Load a game owned by this player. Someone else's game looks exactly like a missing one."""
    query = select(Game).where(Game.id == game_id,
                               Game.anonymous_session_id == anonymous_session_id)
    if for_update:
        query = query.with_for_update()  # serialises concurrent guesses on PostgreSQL
    game = db.scalar(query)
    if game is None:
        raise NotFoundError("Game not found. Start a new game.", code="game_not_found")
    return game


def submit_guess(db: Session, settings: Settings, *, game_id: str, anonymous_session_id: str,
                 guess: str) -> Game:
    """Validate and score a guess. Rejected guesses raise and never use an attempt."""
    game = get_game(db, game_id, anonymous_session_id, for_update=True)
    if game.status is not GameStatus.IN_PROGRESS:
        raise ConflictError("This game is already over. Start a new game.", code="game_over")

    word = guess.strip().upper()
    if not (word.isascii() and word.isalpha()):
        raise AppError("Guesses can only contain the letters A-Z.",
                       code="invalid_characters", status_code=UNPROCESSABLE)
    if len(word) != game.word_length:
        raise AppError(
            f"Your guess has {len(word)} letters; this puzzle needs {game.word_length}.",
            code="wrong_length", status_code=UNPROCESSABLE,
            details={"expected": game.word_length, "received": len(word)})
    if any(entry["guess"] == word for entry in game.guesses):
        raise AppError(f"You already tried {word}.", code="already_guessed",
                       status_code=UNPROCESSABLE)
    if not is_approved_word(db, word):
        raise AppError(f"{word} isn't in the AI word list.", code="not_in_word_list",
                       status_code=UNPROCESSABLE)

    result = evaluate_guess(word, game.vocabulary_word.word)
    # Reassign (not append) so SQLAlchemy notices the JSON column changed.
    game.guesses = [*game.guesses, {"guess": word, "result": [s.value for s in result]}]
    game.attempts += 1
    if is_solved(result):
        game.status = GameStatus.WON
    elif game.attempts >= settings.max_attempts:
        game.status = GameStatus.LOST
    if game.status is not GameStatus.IN_PROGRESS:
        game.completed_at = datetime.now(timezone.utc)
    db.commit()
    return game


def is_approved_word(db: Session, word: str) -> bool:
    return db.scalar(select(Vocabulary.id).where(Vocabulary.word == word,
                                                 Vocabulary.approved.is_(True))) is not None


def use_hint(db: Session, settings: Settings, *, game_id: str,
             anonymous_session_id: str) -> Game:
    """Give one hint (Gemini-written when configured, else the stored one). Never reveals
    the answer; limited to MAX_HINTS_PER_GAME and only while the game is in progress."""
    game = get_game(db, game_id, anonymous_session_id, for_update=True)
    if game.status is not GameStatus.IN_PROGRESS:
        raise ConflictError("This game is already over. Start a new game.", code="game_over")
    if game.hints_used >= settings.max_hints_per_game:
        raise ConflictError("You've already used the hint for this game.",
                            code="no_hints_left",
                            details={"max_hints_per_game": settings.max_hints_per_game})

    hint = make_hint(game.vocabulary_word, [g["guess"] for g in game.guesses], settings)
    game.hints.append(GameHint(text=hint.text, source=hint.source))
    game.hints_used += 1
    db.commit()
    return game


def elapsed_seconds(game: Game, now: datetime | None = None) -> int:
    """Seconds from start to the end of the game, or to now while it's still in progress."""
    end = game.completed_at or now or datetime.now(timezone.utc)
    return max(0, int((_as_utc(end) - _as_utc(game.created_at)).total_seconds()))


def to_state(db: Session, game: Game, settings: Settings) -> GameStateResponse:
    finished = game.status is not GameStatus.IN_PROGRESS
    answer = None
    if finished:
        vocab = game.vocabulary_word
        answer = RevealedAnswer(word=vocab.word, category=vocab.category,
                                definition=vocab.definition,
                                example_sentence=vocab.example_sentence)
    # Meanings of the guessed words (all approved vocabulary), looked up in one query.
    guessed = [g["guess"] for g in game.guesses]
    meanings = {v.word: v for v in db.scalars(
        select(Vocabulary).where(Vocabulary.word.in_(guessed)))} if guessed else {}
    return GameStateResponse(
        game_id=game.id,
        mode=game.game_mode,
        difficulty=game.difficulty,
        word_length=game.word_length,
        max_attempts=settings.max_attempts,
        attempts_used=game.attempts,
        attempts_remaining=max(settings.max_attempts - game.attempts, 0),
        status=game.status,
        guesses=[_guess_result(g, meanings.get(g["guess"])) for g in game.guesses],
        started_at=_as_utc(game.created_at),
        completed_at=_as_utc(game.completed_at) if game.completed_at else None,
        elapsed_seconds=elapsed_seconds(game),
        hints_used=game.hints_used,
        hints_remaining=max(settings.max_hints_per_game - game.hints_used, 0),
        hints=[HintInfo(text=h.text, source=h.source) for h in game.hints],
        answer=answer,
    )


def _guess_result(entry: dict, vocab: Vocabulary | None) -> GuessResult:
    return GuessResult(guess=entry["guess"], result=[LetterState(s) for s in entry["result"]],
                       category=vocab.category if vocab else None,
                       definition=vocab.definition if vocab else None)
