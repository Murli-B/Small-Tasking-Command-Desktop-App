"""Configuration for the real ASTRA voice-assistant runtime."""

from __future__ import annotations

import math
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

DEFAULT_WAKE_WORDS = ("activate astra", "activate")
DEFAULT_STOP_WORDS = ("stop", "stop astra", "exit astra")
DEFAULT_PIPER_MODEL = Path("models/hi_IN-pratham-medium.onnx")
DEFAULT_MUSIC_FILE = Path("assets/back_in_black_intro.mp3")


def _float_env(env: Mapping[str, str], name: str, default: float) -> float:
    value = env.get(name)
    if value is None or not value.strip():
        return default
    try:
        return float(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number, got {value!r}") from exc


def _int_env(env: Mapping[str, str], name: str, default: int) -> int:
    value = env.get(name)
    if value is None or not value.strip():
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {value!r}") from exc


def _words_env(
    env: Mapping[str, str], name: str, default: tuple[str, ...]
) -> tuple[str, ...]:
    value = env.get(name)
    if value is None:
        return default
    words = tuple(item.strip() for item in value.split(",") if item.strip())
    if not words:
        raise ValueError(f"{name} must contain at least one phrase")
    return words


def _path_env(
    env: Mapping[str, str], name: str, default: Path | None, *, optional: bool = False
) -> Path | None:
    if name not in env:
        return default
    value = env[name].strip()
    if not value:
        if optional:
            return None
        raise ValueError(f"{name} cannot be empty")
    return Path(value).expanduser()


@dataclass(frozen=True)
class Settings:
    """Settings are immutable so a running assistant cannot change midway."""

    wake_words: tuple[str, ...] = DEFAULT_WAKE_WORDS
    stop_words: tuple[str, ...] = DEFAULT_STOP_WORDS
    record_seconds: float = 3.0
    input_sample_rate: int = 48_000
    whisper_sample_rate: int = 16_000
    whisper_model_size: str = "tiny"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"
    whisper_language: str = "en"
    audio_device: str | None = None
    piper_model: Path = DEFAULT_PIPER_MODEL
    piper_config: Path | None = None
    music_file: Path | None = DEFAULT_MUSIC_FILE
    greeting: str = "ASTRA active hai. Main tumhari awaaz sun raha hoon."
    stop_message: str = "ASTRA band ho rahi hai."

    def __post_init__(self) -> None:
        if not math.isfinite(self.record_seconds) or self.record_seconds <= 0:
            raise ValueError("record_seconds must be a finite number greater than zero")
        if self.input_sample_rate <= 0 or self.whisper_sample_rate <= 0:
            raise ValueError("sample rates must be greater than zero")
        if not self.wake_words or not self.stop_words:
            raise ValueError("wake_words and stop_words cannot be empty")
        if not self.whisper_model_size.strip():
            raise ValueError("whisper_model_size cannot be empty")

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> Settings:
        """Build settings from ASTRA_* environment variables.

        Paths are intentionally not resolved here: relative paths remain
        relative to the directory from which the user launches ASTRA.
        """

        env = os.environ if environ is None else environ
        return cls(
            wake_words=_words_env(env, "ASTRA_WAKE_WORDS", DEFAULT_WAKE_WORDS),
            stop_words=_words_env(env, "ASTRA_STOP_WORDS", DEFAULT_STOP_WORDS),
            record_seconds=_float_env(env, "ASTRA_RECORD_SECONDS", 3.0),
            input_sample_rate=_int_env(env, "ASTRA_INPUT_SAMPLE_RATE", 48_000),
            whisper_sample_rate=_int_env(env, "ASTRA_WHISPER_SAMPLE_RATE", 16_000),
            whisper_model_size=env.get("ASTRA_WHISPER_MODEL", "tiny"),
            whisper_device=env.get("ASTRA_WHISPER_DEVICE", "cpu"),
            whisper_compute_type=env.get("ASTRA_WHISPER_COMPUTE_TYPE", "int8"),
            whisper_language=env.get("ASTRA_WHISPER_LANGUAGE", "en"),
            audio_device=env.get("ASTRA_AUDIO_DEVICE") or None,
            piper_model=_path_env(env, "ASTRA_PIPER_MODEL", DEFAULT_PIPER_MODEL)
            or DEFAULT_PIPER_MODEL,
            piper_config=_path_env(env, "ASTRA_PIPER_CONFIG", None, optional=True),
            music_file=_path_env(
                env, "ASTRA_MUSIC_FILE", DEFAULT_MUSIC_FILE, optional=True
            ),
            greeting=env.get(
                "ASTRA_GREETING",
                "ASTRA active hai. Main tumhari awaaz sun raha hoon.",
            ),
            stop_message=env.get("ASTRA_STOP_MESSAGE", "ASTRA band ho rahi hai."),
        )
