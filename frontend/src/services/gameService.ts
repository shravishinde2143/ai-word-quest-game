import type { GameState, GuessRequest, HintRequest, StartGameRequest } from '@/types/api';

import { apiRequest } from './apiClient';

/** Gameplay API. The server keeps the answer; responses carry it only after the game ends. */
export const gameService = {
  start: (body: StartGameRequest, signal?: AbortSignal) =>
    apiRequest<GameState>('/game/start', { method: 'POST', body, signal }),

  guess: (body: GuessRequest, signal?: AbortSignal) =>
    apiRequest<GameState>('/game/guess', { method: 'POST', body, signal }),

  /** The server writes the hint (Gemini when configured); the app never sees the key. */
  hint: (body: HintRequest, signal?: AbortSignal) =>
    apiRequest<GameState>('/game/hint', { method: 'POST', body, signal }),

  status: (gameId: string, anonymousSessionId: string, signal?: AbortSignal) =>
    apiRequest<GameState>(
      `/game/status?game_id=${encodeURIComponent(gameId)}` +
        `&anonymous_session_id=${encodeURIComponent(anonymousSessionId)}`,
      { signal },
    ),
};
