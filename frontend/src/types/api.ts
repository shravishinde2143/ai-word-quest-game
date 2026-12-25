/** Mirrors the backend's Pydantic schemas (app/schemas). */

import type { Difficulty, GameMode, GameStatus, LetterState } from './game';

export interface ApiErrorBody {
  success: false;
  error: { code: string; message: string; details?: unknown };
}

export interface HealthResponse {
  status: 'ok' | 'degraded';
  app: string;
  version: string;
  environment: string;
  database: 'ok' | 'error';
  vocabulary_words: number;
  gemini_configured: boolean;
}

export interface GameConfigResponse {
  max_attempts: number;
  supported_word_lengths: number[];
  default_word_length: number;
  difficulties: string[];
  categories: string[];
  max_hints_per_game: number;
}

// ---------- /api/game ----------

export interface StartGameRequest {
  mode: GameMode;
  difficulty: Difficulty;
  word_length: number;
  anonymous_session_id: string;
}

export interface GuessRequest {
  game_id: string;
  anonymous_session_id: string;
  guess: string;
}

export interface HintRequest {
  game_id: string;
  anonymous_session_id: string;
}

export interface GuessResult {
  guess: string;
  result: LetterState[];
  /** Meaning of the guessed word (every accepted guess is an approved term). */
  category?: string | null;
  definition?: string | null;
}

export interface HintInfo {
  text: string;
  /** 'ai' = written by Gemini on the server; 'dataset' = the curated fallback hint. */
  source: 'ai' | 'dataset';
}

/** Only present once the game is won or lost. */
export interface RevealedAnswer {
  word: string;
  category: string;
  definition: string;
  example_sentence: string;
}

export interface GameState {
  game_id: string;
  mode: GameMode;
  difficulty: Difficulty;
  word_length: number;
  max_attempts: number;
  attempts_used: number;
  attempts_remaining: number;
  status: GameStatus;
  guesses: GuessResult[];
  /** ISO timestamps; the server measures the solve time. */
  started_at: string;
  completed_at: string | null;
  /** Seconds since start, frozen once the game ends. */
  elapsed_seconds: number;
  hints_used: number;
  hints_remaining: number;
  hints: HintInfo[];
  answer: RevealedAnswer | null;
}
