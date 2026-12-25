"""Pure Wordle scoring. No database, no I/O, no AI: easy to test and impossible to cheat.

Duplicate letters follow the standard rules:
1. Every exact position match is CORRECT (green) and consumes that answer letter.
2. Remaining guess letters, left to right, are PRESENT (yellow) only while unconsumed copies of
   that letter remain in the answer; otherwise they are ABSENT (grey).

So for answer MODEL, the guess LLAMA scores the first L yellow and the second L grey,
because MODEL contains only one L.
"""

from collections import Counter
from enum import Enum


class LetterState(str, Enum):
    CORRECT = "correct"
    PRESENT = "present"
    ABSENT = "absent"


def evaluate_guess(guess: str, answer: str) -> list[LetterState]:
    """Score `guess` against `answer`. Both must be the same length; comparison ignores case."""
    guess, answer = guess.upper(), answer.upper()
    if len(guess) != len(answer):
        raise ValueError(f"Guess has {len(guess)} letters but the answer has {len(answer)}")

    result = [LetterState.ABSENT] * len(answer)
    unmatched: Counter[str] = Counter()

    # Pass 1: greens. Answer letters not matched in place stay available for yellows.
    for i, (g, a) in enumerate(zip(guess, answer)):
        if g == a:
            result[i] = LetterState.CORRECT
        else:
            unmatched[a] += 1

    # Pass 2: yellows, consuming the remaining letter counts left to right.
    for i, g in enumerate(guess):
        if result[i] is not LetterState.CORRECT and unmatched[g] > 0:
            result[i] = LetterState.PRESENT
            unmatched[g] -= 1

    return result


def is_solved(result: list[LetterState]) -> bool:
    return bool(result) and all(state is LetterState.CORRECT for state in result)
