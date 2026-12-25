import type { GuessResult } from '@/types/api';
import type { LetterState } from '@/types/game';

const RANK: Record<LetterState, number> = { absent: 0, present: 1, correct: 2 };

/** Best-known state for every guessed letter (correct beats present beats absent),
 *  used to colour the on-screen keyboard. */
export function keyboardLetterStates(guesses: readonly GuessResult[]): Record<string, LetterState> {
  const states: Record<string, LetterState> = {};
  for (const { guess, result } of guesses) {
    result.forEach((state, i) => {
      const letter = guess[i];
      if (!letter) return;
      const prev = states[letter];
      if (prev === undefined || RANK[state] > RANK[prev]) states[letter] = state;
    });
  }
  return states;
}

export const isLetter = (key: string) => /^[A-Za-z]$/.test(key);
