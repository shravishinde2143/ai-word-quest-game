import { useCallback, useEffect, useRef, useState } from 'react';

import { ApiError } from '@/services/apiClient';
import { gameService } from '@/services/gameService';
import { getAnonymousSessionId } from '@/storage/storage';
import type { GameState } from '@/types/api';
import type { Difficulty, GameMode } from '@/types/game';

import { formatDuration } from './useElapsedTime';

export interface GameOptions {
  mode: GameMode;
  difficulty: Difficulty;
  wordLength: number;
}

export type GameMessage = { text: string; tone: 'info' | 'error' };

/**
 * Drives one game against the backend: start, type, submit, and the end-of-game state.
 * Rejected guesses (unknown word, wrong length) keep the typed letters so the player can edit.
 */
export function useGame({ mode, difficulty, wordLength }: GameOptions) {
  const [game, setGame] = useState<GameState | null>(null);
  const [input, setInput] = useState('');
  const [starting, setStarting] = useState(true);
  const [startError, setStartError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState<GameMessage | null>(null);

  const sessionRef = useRef<string | null>(null);
  const controllerRef = useRef<AbortController | null>(null);
  // Mirrors of state for handlers that may fire twice before React re-renders (fast typing).
  const inputRef = useRef('');
  const busyRef = useRef(false);

  const updateInput = (value: string) => {
    inputRef.current = value;
    setInput(value);
  };

  const start = useCallback(async () => {
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;
    setStarting(true);
    setStartError(null);
    setMessage(null);
    updateInput('');
    try {
      sessionRef.current ??= await getAnonymousSessionId();
      const state = await gameService.start(
        { mode, difficulty, word_length: wordLength, anonymous_session_id: sessionRef.current },
        controller.signal,
      );
      if (controller.signal.aborted) return;
      setGame(state);
      if (state.status !== 'in_progress') setMessage(endMessage(state)); // resumed finished daily
    } catch (err) {
      if (controller.signal.aborted) return;
      setGame(null);
      setStartError(errorText(err));
    } finally {
      if (!controller.signal.aborted) setStarting(false);
    }
  }, [mode, difficulty, wordLength]);

  useEffect(() => {
    void start();
    return () => controllerRef.current?.abort();
  }, [start]);

  const playable = game?.status === 'in_progress' && !starting;

  const addLetter = useCallback(
    (letter: string) => {
      if (!playable || busyRef.current || !game) return;
      if (inputRef.current.length >= game.word_length) return;
      updateInput(inputRef.current + letter.toUpperCase());
      setMessage(null);
    },
    [playable, game],
  );

  const removeLetter = useCallback(() => {
    if (!playable || busyRef.current) return;
    updateInput(inputRef.current.slice(0, -1));
    setMessage(null);
  }, [playable]);

  const submit = useCallback(async () => {
    if (!playable || busyRef.current || !game || !sessionRef.current) return;
    const guess = inputRef.current;
    if (guess.length < game.word_length) {
      setMessage({ text: `Type ${game.word_length} letters before pressing Enter.`, tone: 'error' });
      return;
    }
    busyRef.current = true;
    setSubmitting(true);
    setMessage(null);
    try {
      const state = await gameService.guess({
        game_id: game.game_id,
        anonymous_session_id: sessionRef.current,
        guess,
      });
      setGame(state);
      updateInput('');
      if (state.status !== 'in_progress') setMessage(endMessage(state));
    } catch (err) {
      // The guess didn't count; keep the letters so the player can fix them.
      setMessage({ text: errorText(err), tone: 'error' });
      if (err instanceof ApiError && err.status === 409) {
        // Game already over (e.g. finished in another tab): resync with the server.
        try {
          const state = await gameService.status(game.game_id, sessionRef.current);
          setGame(state);
          updateInput('');
          setMessage(endMessage(state));
        } catch {
          /* keep the 409 message */
        }
      }
    } finally {
      busyRef.current = false;
      setSubmitting(false);
    }
  }, [playable, game]);

  const [hintLoading, setHintLoading] = useState(false);

  const requestHint = useCallback(async () => {
    if (!playable || busyRef.current || !game || !sessionRef.current) return;
    if (game.hints_remaining <= 0) return;
    busyRef.current = true;
    setHintLoading(true);
    setMessage(null);
    try {
      const state = await gameService.hint({
        game_id: game.game_id,
        anonymous_session_id: sessionRef.current,
      });
      setGame(state);
    } catch (err) {
      setMessage({ text: errorText(err), tone: 'error' });
    } finally {
      busyRef.current = false;
      setHintLoading(false);
    }
  }, [playable, game]);

  return {
    game,
    input,
    starting,
    startError,
    submitting,
    hintLoading,
    message,
    playable,
    addLetter,
    removeLetter,
    submit,
    requestHint,
    restart: start,
  };
}

function endMessage(state: GameState): GameMessage {
  const time = formatDuration(state.elapsed_seconds);
  if (state.status === 'won') {
    const n = state.attempts_used;
    return { text: `Solved in ${n} ${n === 1 ? 'guess' : 'guesses'} · ${time}!`, tone: 'info' };
  }
  return {
    text: `Out of guesses after ${time}. The word was ${state.answer?.word ?? 'hidden'}.`,
    tone: 'info',
  };
}

function errorText(err: unknown): string {
  return err instanceof ApiError ? err.message : 'Something went wrong. Please try again.';
}
