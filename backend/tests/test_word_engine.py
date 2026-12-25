"""Phase 2: pure Wordle scoring, including duplicate letters, for every length 4-10."""

import random
from collections import Counter

import pytest

from app.services.word_engine import LetterState, evaluate_guess, is_solved

C, P, A = LetterState.CORRECT, LetterState.PRESENT, LetterState.ABSENT


def states(code: str) -> list[LetterState]:
    """'cpa' -> [CORRECT, PRESENT, ABSENT]"""
    return [{"c": C, "p": P, "a": A}[ch] for ch in code]


CASES = [
    # (guess, answer, expected)  – every one hand-checked against the two-pass rules
    # length 4
    ("NOON", "NODE", "ccaa"),         # O at 3rd place absent: the only O is already green
    ("DATA", "TASK", "acpa"),         # second A absent: TASK has one A, used by the green
    ("RANK", "RANK", "cccc"),
    ("BYTE", "LOSS", "aaaa"),
    # length 5
    ("LLAMA", "MODEL", "paapa"),      # first L yellow, second L grey: MODEL has one L
    ("EERIE", "THOSE", "aaaac"),      # the green E consumes the only E: earlier Es grey
    ("ROBOT", "TOKEN", "acaap"),      # second O grey because the only O is already green
    ("MODEL", "MODEL", "ccccc"),
    # length 6
    ("COOKIE", "VECTOR", "ppaaap"),   # one O yellow, the repeat grey
    ("TENSOR", "TENSOR", "cccccc"),
    # length 7
    ("SOFTMAX", "SIGMOID", "cpaapaa"),
    ("PADDING", "DROPOUT", "papaaaa"),  # only the first D is yellow: DROPOUT has one D
    # length 8
    ("BACKBONE", "BASELINE", "ccaaaacc"),  # repeated B grey: the only B is already green
    ("SEQUENCE", "ENSEMBLE", "ppaappac"),  # three Es: one green, two yellow (answer has 3)
    # length 9
    ("ATTENTION", "INFERENCE", "aaacpapap"),  # both Ns yellow: INFERENCE has two spare Ns
    ("ALGORITHM", "ALGORITHM", "ccccccccc"),
    # length 10
    ("CLASSIFIER", "CLUSTERING", "ccacaaacpp"),  # extra S and I grey once greens use them
    ("PERPLEXITY", "PERPLEXITY", "cccccccccc"),
]


@pytest.mark.parametrize("guess,answer,expected", CASES, ids=[f"{g}-vs-{a}" for g, a, _ in CASES])
def test_evaluate_guess(guess, answer, expected):
    assert evaluate_guess(guess, answer) == states(expected)


def test_every_supported_length_is_covered():
    assert {len(a) for _, a, _ in CASES} == set(range(4, 11))


def test_llama_vs_model_letter_by_letter():
    result = evaluate_guess("LLAMA", "MODEL")
    assert result[0] is P  # L exists in MODEL (position 5)
    assert result[1] is A  # ...but only once, so the second L is grey
    assert result[3] is P  # M is MODEL's first letter
    assert result[2] is A and result[4] is A  # no A in MODEL


def test_case_insensitive():
    assert evaluate_guess("llama", "Model") == evaluate_guess("LLAMA", "MODEL")


def test_length_mismatch_raises():
    with pytest.raises(ValueError):
        evaluate_guess("TOKEN", "TOKENS")


def test_is_solved():
    assert is_solved(evaluate_guess("AGENT", "AGENT"))
    assert not is_solved(evaluate_guess("AGENT", "EMBED"))
    assert not is_solved([])


@pytest.mark.parametrize("length", range(4, 11))
def test_scoring_invariants_on_random_words(length):
    """For random words over a tiny alphabet (so duplicates are frequent):
    - CORRECT exactly where the letters match;
    - for each letter, CORRECT + PRESENT == min(count in guess, count in answer);
    - yellows go to the leftmost non-green copies."""
    rng = random.Random(length)
    for _ in range(500):
        guess = "".join(rng.choice("ABC") for _ in range(length))
        answer = "".join(rng.choice("ABC") for _ in range(length))
        result = evaluate_guess(guess, answer)

        assert [r is C for r in result] == [g == a for g, a in zip(guess, answer)]

        g_count, a_count = Counter(guess), Counter(answer)
        for letter in g_count:
            marked = sum(1 for g, r in zip(guess, result) if g == letter and r is not A)
            assert marked == min(g_count[letter], a_count[letter])

        for letter in g_count:
            non_green = [r for g, r in zip(guess, result) if g == letter and r is not C]
            # once a copy is ABSENT, no later copy of that letter may be PRESENT
            assert non_green == sorted(non_green, key=lambda s: s is A)
