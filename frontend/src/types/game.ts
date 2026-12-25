export type Difficulty = 'beginner' | 'intermediate' | 'advanced';
export type GameMode = 'daily' | 'unlimited';
export type GameStatus = 'in_progress' | 'won' | 'lost';
/** Score for one letter of a submitted guess (from the backend). */
export type LetterState = 'correct' | 'present' | 'absent';
/** What a board tile shows: a scored letter, a typed-but-unsubmitted letter, or nothing. */
export type TileState = LetterState | 'empty' | 'pending';

export interface GameSettings {
  difficulty: Difficulty;
  wordLength: number;
}
