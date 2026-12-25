"""In-game hints written by Gemini, with the curated dataset hint as a safe fallback.

Gemini runs only on the server (the API key never reaches the app) and only writes hint
text; it never decides whether a guess is valid. Every AI hint is checked for leaks before
use, and any failure (no key, timeout, API error, leak, empty or overlong text) falls back
to the word's stored hint, so the player always gets a hint.
"""

import logging
import re
from dataclasses import dataclass

from app.core.config import Settings
from app.models import HintSource, Vocabulary

logger = logging.getLogger("ai_word_quest")

MAX_HINT_CHARS = 240

SYSTEM_INSTRUCTION = (
    "You write a single hint for a word-guessing game about AI and technology terms. "
    "Rules: one sentence of at most 25 words. Never write the secret word, any part of it, "
    "or its spelling. Never mention letters, letter positions, the number of letters, "
    "rhymes, or what an acronym stands for. Describe what the term means or how it is "
    "used, so a learner can work it out. Reply with the hint text only."
)


@dataclass(frozen=True)
class Hint:
    text: str
    source: HintSource


def make_hint(vocab: Vocabulary, previous_guesses: list[str], settings: Settings) -> Hint:
    """Return an AI-written hint when Gemini is configured and safe, else the stored hint."""
    fallback = Hint(vocab.hint, HintSource.DATASET)
    if not settings.gemini_configured:
        return fallback
    try:
        raw = ask_gemini(build_prompt(vocab, previous_guesses), settings)
    except Exception:  # network, quota, safety block, bad model name...
        logger.warning("Gemini hint failed; using the stored hint", exc_info=True)
        return fallback
    text = clean_hint(raw)
    if text is None or reveals_word(text, vocab.word):
        logger.info("Gemini hint rejected (empty, too long or leaking); using the stored hint")
        return fallback
    return Hint(text, HintSource.AI)


def build_prompt(vocab: Vocabulary, previous_guesses: list[str]) -> str:
    tried = ", ".join(previous_guesses) if previous_guesses else "none yet"
    return (
        f"Secret word: {vocab.word}\n"
        f"Category: {vocab.category}\n"
        f"Difficulty: {vocab.difficulty.value}\n"
        f"Meaning: {vocab.definition}\n"
        f"The player has already tried: {tried}\n"
        "Write a fresh hint that differs from this existing one: "
        f"{vocab.hint}"
    )


def ask_gemini(prompt: str, settings: Settings) -> str:
    """One Gemini call. Isolated so tests can replace it without network access."""
    from google import genai  # imported lazily: only needed when a key is configured
    from google.genai import types

    client = genai.Client(
        api_key=settings.gemini_api_key,
        http_options=types.HttpOptions(timeout=int(settings.gemini_timeout_seconds * 1000)),
    )
    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=prompt,
        # No thinking_config: its options differ between model generations (Gemini 3.x
        # rejects thinking_budget), and the model's default works. The token ceiling leaves
        # room for any thinking; clean_hint() still caps the hint's length.
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.8,
            max_output_tokens=1024,
        ),
    )
    return response.text or ""


def clean_hint(raw: str) -> str | None:
    text = re.sub(r"^(hint|clue)\s*:\s*", "", " ".join(raw.split()), flags=re.IGNORECASE)
    text = text.strip().strip('"“”\'').strip()
    if not text or len(text) > MAX_HINT_CHARS:
        return None
    return text


def reveals_word(text: str, word: str) -> bool:
    """True if the hint contains the word, also inside other words or spelled out (T-O-K-E-N)."""
    lower, target = text.lower(), word.lower()
    if target in lower:
        return True
    spelled = r"(?<![a-z])" + r"[^a-z]+".join(map(re.escape, target)) + r"(?![a-z])"
    return re.search(spelled, lower) is not None
