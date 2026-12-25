# AI WORD QUEST â€“ Backend (FastAPI)

Python 3.11+ Â· FastAPI Â· SQLAlchemy 2 Â· Pydantic 2 Â· SQLite (dev) / PostgreSQL (prod)

## Setup (Windows PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env          # then edit .env if needed
python -m app.database.init_db  # creates tables + loads the starter vocabulary
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

macOS/Linux: use `source .venv/bin/activate` and `cp .env.example .env`.

- API docs (Swagger): http://localhost:8000/docs
- Health check: http://localhost:8000/api/health
- Public game config: http://localhost:8000/api/config

`--host 0.0.0.0` lets a phone running Expo Go on the same Wi-Fi reach the API.

## Tests

```powershell
pytest
```

Tests use an isolated in-memory SQLite database; they never touch `ai_word_quest.db`.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./ai_word_quest.db` | SQLAlchemy URL. Production: `postgresql+psycopg://user:pass@host:5432/db` |
| `SEED_ON_STARTUP` | `true` | Insert any words from `app/data/seed_vocabulary.json` that are missing from the DB at startup |
| `CORS_ORIGINS` | `http://localhost:8081,...` | Comma-separated origins allowed to call the API |
| `GEMINI_API_KEY` | *(empty)* | Google Gemini key. **Backend only, never put it in the frontend.** Writes the in-game hint; when empty, the word's stored hint is used |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Gemini model name |
| `GEMINI_TIMEOUT_SECONDS` | `10` | After this the stored hint is used instead |
| `MAX_ATTEMPTS` | `6` | Guesses per game |
| `MIN_WORD_LENGTH` / `MAX_WORD_LENGTH` | `4` / `10` | Supported board widths |
| `DEFAULT_WORD_LENGTH` | `5` | Default board width |
| `MAX_HINTS_PER_GAME` | `1` | Hints allowed per game |
| `AI_RATE_LIMIT_PER_MINUTE` | `10` | Per-client limit on AI endpoints |

## Structure

```
app/
  main.py            FastAPI app factory, CORS, lifespan (create tables + seed)
  core/config.py     Typed settings from env/.env
  core/errors.py     Structured error responses {"success": false, "error": {...}}
  database/          Engine/session, init_db + seeding
  models/            Vocabulary, Game, DailyChallenge, UserStatistics, enums
  schemas/           Pydantic request/response models
  api/routes/        Route modules (health/config in Phase 1)
  services/          Game engine, AI services (later phases)
  data/              Seed vocabulary (expanded in Phase 2)
tests/
```

## Game API (Phase 2)

| Endpoint | Body / query | Notes |
|---|---|---|
| `POST /api/game/start` | `mode` (`unlimited`/`daily`), `difficulty`, `word_length` (optional), `anonymous_session_id` | Daily returns the player's existing game for today if there is one. Unlimited avoids the player's recent answers. |
| `POST /api/game/guess` | `game_id`, `anonymous_session_id`, `guess` | Scores the guess. |
| `POST /api/game/hint` | `game_id`, `anonymous_session_id` | Uses the game's one hint (does not cost a guess). |
| `GET /api/game/status` | `?game_id=&anonymous_session_id=` | Current board. |

All four return the same game state. `answer` is `null` until the game is won or lost.
The state also carries:
- **Meanings:** each entry in `guesses` includes the guessed word's `category` and `definition`.
  They depend only on the guessed word, so they say nothing about the answer.
- **Timer:** `started_at`, `completed_at` and `elapsed_seconds`, measured by the server and
  frozen when the game ends.
- **Hints:** `hints` (`text`, `source`: `ai` or `dataset`), `hints_used`, `hints_remaining`.

**Hints:** with `GEMINI_API_KEY` set, Gemini writes a fresh one-sentence clue from the
word's meaning and the player's guesses (`app/services/hint_service.py`). The clue is rejected
if it contains the answer, hides it inside another word or spells it out, or is empty or too long.
In that case, or on any Gemini error or timeout, the curated hint stored with the word is used.
Without a key the stored hint is always used. Extra errors: `no_hints_left` (409), and
`game_over` (409) after the game ends. Hints are stored in the `game_hints` table, which
startup creates in existing databases automatically.
Rejected guesses return 422 and **do not use an attempt**: `wrong_length`, `invalid_characters`,
`not_in_word_list`, `already_guessed`. Other errors:
- `unsupported_word_length` (422) and `insufficient_vocabulary` (422) on start
- `game_over` (409) when guessing in a finished game
- `game_not_found` (404), also returned for another player's game

Guess validity comes only from approved `vocabulary` rows. Gemini is never consulted for it.

The vocabulary has 652 terms across 14 categories, including AI Models, Programming Languages,
Tools & Skills and Engineering. Every length (4-10) Ã— difficulty cell has at least 16 words.
Scoring lives in `app/services/word_engine.py` (greens first, then yellows from the remaining letter counts).

Startup inserts any seed words missing from the database, so growing `seed_vocabulary.json`
also updates an existing dev database. Existing rows are never modified.

## Data-integrity rules enforced by the database

- `vocabulary.word` is unique; only `approved = true` words are playable.
- `daily_challenges` is unique per `(challenge_date, difficulty, word_length)`, so every player gets the same answer.
- `games` is unique per `(player, daily_challenge_id)`, so the same daily puzzle can't be replayed. Unlimited games have no daily ID and are unrestricted.
- Every game must belong to a `user_id` or an `anonymous_session_id`.
