import type { Difficulty, GameMode } from '@/types/game';

/** Local fallbacks. The backend's /api/config is the source of truth when reachable. */
export const MAX_ATTEMPTS = 6;
export const MIN_WORD_LENGTH = 4;
export const MAX_WORD_LENGTH = 10;
export const DEFAULT_WORD_LENGTH = 5;

export const WORD_LENGTHS: readonly number[] = Array.from(
  { length: MAX_WORD_LENGTH - MIN_WORD_LENGTH + 1 },
  (_, i) => MIN_WORD_LENGTH + i,
);

export const DIFFICULTIES: readonly Difficulty[] = ['beginner', 'intermediate', 'advanced'];
export const DEFAULT_DIFFICULTY: Difficulty = 'beginner';

export const DIFFICULTY_LABELS: Record<Difficulty, string> = {
  beginner: 'Beginner · Easy',
  intermediate: 'Intermediate · Medium',
  advanced: 'Advanced · Hard',
};

export const MODE_LABELS: Record<GameMode, string> = {
  daily: 'Daily Challenge',
  unlimited: 'Unlimited',
};
