import { useEffect, useState } from 'react';

import type { GameState } from '@/types/api';

/**
 * Live solve timer. The server's `elapsed_seconds` is the source of truth (so the device
 * clock can't skew it, and a resumed daily keeps its time); between responses we count
 * forward locally, and once the game ends the server's frozen value is shown.
 */
export function useElapsedTime(game: GameState | null): number {
  const running = game?.status === 'in_progress';
  const serverSeconds = game?.elapsed_seconds ?? 0;
  const [seconds, setSeconds] = useState(serverSeconds);

  useEffect(() => {
    setSeconds(serverSeconds);
    if (!running) return;
    const receivedAt = Date.now();
    const id = setInterval(() => {
      setSeconds(serverSeconds + Math.floor((Date.now() - receivedAt) / 1000));
    }, 1000);
    return () => clearInterval(id);
    // `game` changes on every server response; re-anchor the clock to it each time.
  }, [game, serverSeconds, running]);

  return seconds;
}

/** 75 → "1:15", 3725 → "1:02:05". */
export function formatDuration(totalSeconds: number): string {
  const s = Math.max(0, Math.floor(totalSeconds));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = String(s % 60).padStart(2, '0');
  return h > 0 ? `${h}:${String(m).padStart(2, '0')}:${sec}` : `${m}:${sec}`;
}
