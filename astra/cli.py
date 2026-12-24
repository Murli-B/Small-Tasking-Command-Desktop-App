"""Command-line entry point for ASTRA."""

# The CLI is the final boundary for hardware and model initialization errors.
# ruff: noqa: BLE001

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

from . import __version__
from .assistant import Assistant
from .audio import WhisperRecognizer
from .config import Settings
from .demo import run_demo
from .diagnostics import check_installation
from .keyboard import EscapeListener
from .output import FFplayMusicPlayer, PiperSpeaker


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="astra",
        description="ASTRA voice-assistant prototype for Kali Linux",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="run scripted activation/stop commands without audio hardware",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="check real-runtime dependencies and configured files",
    )
    parser.add_argument(
        "--whisper-model", help="Whisper model size, for example tiny or base"
    )
    parser.add_argument(
        "--piper-model", type=Path, help="path to the Hindi Piper ONNX model"
    )
    music_group = parser.add_mutually_exclusive_group()
    music_group.add_argument(
        "--music", type=Path, help="path to the music file to loop"
    )
    music_group.add_argument(
        "--no-music", action="store_true", help="disable background music"
    )
    parser.add_argument("--record-seconds", type=float, help="microphone clip length")
    parser.add_argument("--device", help="PortAudio input device name or index")
    return parser


def _settings_from_args(args: argparse.Namespace) -> Settings:
    settings = Settings.from_env()
    overrides = {}
    if args.whisper_model is not None:
        overrides["whisper_model_size"] = args.whisper_model
    if args.piper_model is not None:
        overrides["piper_model"] = args.piper_model
    if args.record_seconds is not None:
        overrides["record_seconds"] = args.record_seconds
    if args.device is not None:
        overrides["audio_device"] = args.device
    if args.no_music:
        overrides["music_file"] = None
    elif args.music is not None:
        overrides["music_file"] = args.music
    if overrides:
        settings = replace(settings, **overrides)
    return settings


def _print_issues(issues: list[str]) -> None:
    for issue in issues:
        print(f"  - {issue}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.demo:
        result = run_demo()
        print(result.output, end="")
        print("\nDemo complete: scripted commands only; no microphone or models used.")
        return 0

    try:
        settings = _settings_from_args(args)
    except ValueError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    issues = check_installation(settings)
    if args.check:
        if issues:
            print("ASTRA setup is incomplete:", file=sys.stderr)
            _print_issues(issues)
            return 1
        print("ASTRA real-runtime configuration looks ready.")
        return 0
    if issues:
        print("ASTRA setup is incomplete:", file=sys.stderr)
        _print_issues(issues)
        print(
            "Run 'python -m astra --check' for details, or use --demo.", file=sys.stderr
        )
        return 2

    try:
        recognizer = WhisperRecognizer(settings)
        speaker = PiperSpeaker(settings.piper_model, settings.piper_config)
        music = FFplayMusicPlayer(settings.music_file) if settings.music_file else None
        assistant = Assistant(
            settings,
            recognizer=recognizer,
            speaker=speaker,
            music_player=music,
            escape_listener=EscapeListener(),
        )
        assistant.run()
    except KeyboardInterrupt:
        return 0
    except Exception as exc:
        print(f"ASTRA could not start: {exc}", file=sys.stderr)
        return 2
    return 0
