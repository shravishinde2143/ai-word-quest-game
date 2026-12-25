"""Request/response models for /api/game.

Secrecy rule: GameStateResponse has no field that carries the answer while a game is in
progress. `answer` is populated only once the game is won or lost.
"""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import Difficulty, GameMode, GameStatus, HintSource
from app.services.word_engine import LetterState

# Opaque client-generated ID (UUID from the app); restricted so it is safe to store and log.
SESSION_ID_PATTERN = r"^[A-Za-z0-9_-]{8,64}$"


class StartGameRequest(BaseModel):
    mode: GameMode = GameMode.UNLIMITED
    difficulty: Difficulty = Difficulty.BEGINNER
    word_length: int | None = Field(
        default=None, description="Board width. Defaults to the server's DEFAULT_WORD_LENGTH.")
    anonymous_session_id: str = Field(pattern=SESSION_ID_PATTERN)


class GuessRequest(BaseModel):
    game_id: str = Field(min_length=1, max_length=36)
    anonymous_session_id: str = Field(pattern=SESSION_ID_PATTERN)
    # Generous upper bound only; length and letters are checked by the game service so the
    # player gets a specific message (wrong length, invalid characters, unknown word).
    guess: str = Field(min_length=1, max_length=40)


class HintRequest(BaseModel):
    game_id: str = Field(min_length=1, max_length=36)
    anonymous_session_id: str = Field(pattern=SESSION_ID_PATTERN)


class GuessResult(BaseModel):
    guess: str
    result: list[LetterState]
    # Every accepted guess is an approved word, so its meaning can be shown straight away.
    # This describes the guessed word, not the answer.
    category: str | None = None
    definition: str | None = None


class HintInfo(BaseModel):
    text: str
    source: HintSource = Field(description="'ai' if Gemini wrote it, 'dataset' for the stored hint")


class RevealedAnswer(BaseModel):
    """Sent only after the game has ended."""

    word: str
    category: str
    definition: str
    example_sentence: str


class GameStateResponse(BaseModel):
    game_id: str
    mode: GameMode
    difficulty: Difficulty
    word_length: int
    max_attempts: int
    attempts_used: int
    attempts_remaining: int
    status: GameStatus
    guesses: list[GuessResult]
    # Timer: measured by the server from game start to the winning or final guess.
    started_at: datetime
    completed_at: datetime | None = None
    elapsed_seconds: int = Field(
        description="Seconds since start, frozen once the game ends")
    hints_used: int
    hints_remaining: int
    hints: list[HintInfo] = []
    answer: RevealedAnswer | None = None
