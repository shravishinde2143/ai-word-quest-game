# AI WORD QUEST

A Wordle-style puzzle where every answer and every valid guess is an approved AI or tech term.
It runs on web, Android and iOS from one Expo codebase, with a FastAPI backend that keeps the answers secret
and is the only place that calls Google Gemini.

```
ai-word-quest/
├── frontend/   Expo + React Native + TypeScript + Expo Router (web / Android / iOS)
└── backend/    FastAPI + SQLAlchemy + Pydantic (SQLite dev, PostgreSQL prod)
```

## Architecture

```
 Expo app (web/iOS/Android)                 FastAPI backend                    Data / AI
 ─────────────────────────                  ───────────────                    ─────────
 Screens (Expo Router)                      /api/health, /api/config     ┌──► SQLite / PostgreSQL
 Hooks  ──► services/apiClient ──HTTP JSON──► /api/game/*  (Phase 2/4)  ─┤    (vocabulary, games,
 AsyncStorage: settings, stats,             /api/vocabulary/* (Ph. 2)    │     daily challenges, stats)
   anonymous session id, offline            /api/game/hint (Phase 5) ────┴──► Google Gemini
                                            (answers never sent before game ends;   (key only in backend .env)
                                             Gemini never decides guess validity)
```

Key decisions:
- **Answers stay server-side.** The client gets tile colours per guess. It only sees the word once the game is over.
- **Validation is database-driven.** A guess is valid only if it is an `approved` vocabulary row of the right length. Gemini suggests candidate words, but only after admin approval do they become playable.
- **Daily fairness.** `daily_challenges` is unique per `(UTC date, difficulty, length)`, and a player can have only one game per challenge.
- **Anonymous first.** The app generates a random session ID and keeps stats in AsyncStorage. Registered users get server-side statistics later.

## Quick start (Windows PowerShell)

**1. Backend** (terminal 1)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
pytest
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Open http://localhost:8000/docs to check it's running.

**2. Frontend** (terminal 2)
```powershell
cd frontend
npm install
npm run setup        # installs Expo SDK 58-compatible versions of every package
copy .env.example .env
npx expo start       # press w for web, or scan the QR code with Expo Go
```

The home screen shows a **Server status** card. Green dots mean the app reached FastAPI and the database.
On a phone with Expo Go, the phone and PC must be on the same Wi-Fi. If Windows Firewall prompts, allow Python on private networks.

## Phases

| Phase | Scope | Status |
|---|---|---|
| 1 | Project setup, config, DB models, health/config API, Expo shell | ✅ |
| 2 | Vocabulary dataset, word validation, duplicate-letter engine, board, keyboard | ✅ |
| 3 | Home/game screens, selectors, responsive layout | – |
| 4 | Daily Challenge + Unlimited modes, persistence | – |
| 5 | Gemini hints, explanations, word generator, coach | – |
| 6 | Statistics dashboard | – |
| 7 | Testing on all platforms, deployment | – |

See `backend/README.md` for environment variables and API details.
