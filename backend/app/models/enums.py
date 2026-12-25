"""Shared enumerations (stored as plain strings for SQLite/PostgreSQL portability)."""

from enum import Enum


class Difficulty(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class GameMode(str, Enum):
    DAILY = "daily"
    UNLIMITED = "unlimited"


class GameStatus(str, Enum):
    IN_PROGRESS = "in_progress"
    WON = "won"
    LOST = "lost"


class Category(str, Enum):
    """Vocabulary themes (also used for the optional daily themes feature)."""

    AI = "AI"
    ML = "ML"
    DEEP_LEARNING = "Deep Learning"
    NLP = "NLP"
    GENERATIVE_AI = "Generative AI"
    LLM = "LLM"
    RAG_AGENTS = "RAG & Agents"
    VECTOR_DB = "Vector Databases"
    DATA = "Data"
    COMPUTING = "Computing"
    AI_MODELS = "AI Models"
    PROGRAMMING_LANGUAGES = "Programming Languages"
    TOOLS_SKILLS = "Tools & Skills"
    ENGINEERING = "Engineering"


class HintSource(str, Enum):
    AI = "ai"  # written by Gemini for this game
    DATASET = "dataset"  # the curated hint stored with the word (fallback)
