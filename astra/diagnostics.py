"""Dependency and file checks for the real (non-demo) runtime."""

from __future__ import annotations

import shutil
from importlib.util import find_spec
from pathlib import Path

from .config import Settings


def check_installation(settings: Settings) -> list[str]:
    """Return actionable setup problems without starting any audio hardware."""

    issues: list[str] = []
    for module, extra in (
        ("numpy", "voice"),
        ("sounddevice", "voice"),
        ("faster_whisper", "voice"),
    ):
        if find_spec(module) is None:
            issues.append(
                f"Python package '{module}' is missing (install the '{extra}' extra)"
            )

    if (
        settings.input_sample_rate != settings.whisper_sample_rate
        and shutil.which("ffmpeg") is None
    ):
        issues.append(
            "FFmpeg ('ffmpeg') is missing; install ffmpeg for audio conversion"
        )

    if settings.piper_model is not None:
        if not Path(settings.piper_model).is_file():
            issues.append(f"Piper model not found: {settings.piper_model}")
        if shutil.which("piper") is None:
            issues.append("Piper CLI ('piper') is missing; install the 'piper' extra")
        if shutil.which("aplay") is None:
            issues.append("ALSA player ('aplay') is missing; install alsa-utils")

    if settings.music_file is not None:
        if not Path(settings.music_file).is_file():
            issues.append(
                f"Music file not found: {settings.music_file} (or use --no-music)"
            )
        if shutil.which("ffplay") is None:
            issues.append("Music player ('ffplay') is missing; install ffmpeg")
    return issues
