"""Gameplay endpoints. Responses never include the answer while a game is in progress."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.schemas.common import ErrorResponse
from app.schemas.game import (SESSION_ID_PATTERN, GameStateResponse, GuessRequest,
                              HintRequest, StartGameRequest)
from app.services import game_service

router = APIRouter(prefix="/game", tags=["game"])

_errors = {
    404: {"model": ErrorResponse, "description": "Game not found (or not yours)"},
    409: {"model": ErrorResponse, "description": "Game already finished"},
    422: {"model": ErrorResponse,
          "description": "Invalid request or rejected guess (no attempt used)"},
}


@router.post("/start", response_model=GameStateResponse, responses={422: _errors[422]})
def start_game(body: StartGameRequest, db: Session = Depends(get_db),
               settings: Settings = Depends(get_settings)) -> GameStateResponse:
    """Start an unlimited game, or join today's daily challenge (resumes it if already started)."""
    game = game_service.start_game(
        db, settings, mode=body.mode, difficulty=body.difficulty, word_length=body.word_length,
        anonymous_session_id=body.anonymous_session_id)
    return game_service.to_state(db, game, settings)


@router.post("/guess", response_model=GameStateResponse, responses=_errors)
def guess(body: GuessRequest, db: Session = Depends(get_db),
          settings: Settings = Depends(get_settings)) -> GameStateResponse:
    """Score a guess. Wrong length, invalid letters, repeats and unknown words return 422
    and do not use an attempt."""
    game = game_service.submit_guess(db, settings, game_id=body.game_id,
                                     anonymous_session_id=body.anonymous_session_id,
                                     guess=body.guess)
    return game_service.to_state(db, game, settings)


@router.post("/hint", response_model=GameStateResponse,
             responses={404: _errors[404],
                        409: {"model": ErrorResponse,
                              "description": "Game already finished, or no hints left"},
                        422: _errors[422]})
def hint(body: HintRequest, db: Session = Depends(get_db),
         settings: Settings = Depends(get_settings)) -> GameStateResponse:
    """Use the game's hint. Gemini writes it when GEMINI_API_KEY is set (checked so it never
    contains the answer); otherwise, or if Gemini fails, the word's stored hint is used."""
    game = game_service.use_hint(db, settings, game_id=body.game_id,
                                 anonymous_session_id=body.anonymous_session_id)
    return game_service.to_state(db, game, settings)


@router.get("/status",response_model=GameStateResponse,
            responses={404: _errors[404], 422: _errors[422]})
def status(game_id: str = Query(min_length=1, max_length=36),
           anonymous_session_id: str = Query(pattern=SESSION_ID_PATTERN),
           db: Session = Depends(get_db),
           settings: Settings = Depends(get_settings)) -> GameStateResponse:
    game = game_service.get_game(db, game_id, anonymous_session_id)
    return game_service.to_state(db, game, settings)
