"""Command normalization and classification for ASTRA.

Only the commands documented by the prototype are recognized.  In particular,
this module deliberately does not execute shell commands or open applications.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


class CommandKind(str, Enum):
    """The small set of commands supported by the prototype."""

    WAKE = "wake"
    STOP = "stop"
    IGNORE = "ignore"


@dataclass(frozen=True)
class Command:
    """A classified transcript and its normalized representation."""

    kind: CommandKind
    text: str
    normalized: str


def normalize_text(text: str) -> str:
    """Make a transcript safe for simple, punctuation-insensitive matching."""

    if not text:
        return ""
    normalized = re.sub(r"[^\w\s]", " ", text.casefold().replace("_", " "))
    return " ".join(normalized.split())


def _contains_phrase(normalized_text: str, phrase: str) -> bool:
    """Match a whole phrase, rather than a substring such as 'inactive'."""

    phrase = normalize_text(phrase)
    if not phrase:
        return False
    return f" {phrase} " in f" {normalized_text} "


def classify_command(
    text: str,
    wake_words: tuple[str, ...] = ("activate astra", "activate"),
    stop_words: tuple[str, ...] = ("stop", "stop astra", "exit astra"),
) -> Command:
    """Classify a transcript without performing any side effects.

    Stop phrases are checked first so a transcript containing both activation
    and stop language always takes the safe shutdown path.
    """

    normalized = normalize_text(text)
    if not normalized:
        return Command(CommandKind.IGNORE, text, normalized)

    if any(_contains_phrase(normalized, phrase) for phrase in stop_words):
        return Command(CommandKind.STOP, text, normalized)
    if any(_contains_phrase(normalized, phrase) for phrase in wake_words):
        return Command(CommandKind.WAKE, text, normalized)
    return Command(CommandKind.IGNORE, text, normalized)
