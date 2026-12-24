"""Small, dependency-free console HUD for ASTRA."""

from __future__ import annotations

import os
import sys
from typing import TextIO


class ConsoleHud:
    """Write readable status lines, optionally using ANSI colors.

    The HUD is intentionally line-based instead of using curses.  This makes it
    usable over SSH and makes its output easy to test and capture.
    """

    def __init__(self, stream: TextIO | None = None, color: bool | None = None) -> None:
        self.stream = stream if stream is not None else sys.stdout
        if color is None:
            color = bool(
                getattr(self.stream, "isatty", lambda: False)()
                and not os.environ.get("NO_COLOR")
            )
        self.color = color

    def _write(self, message: str) -> None:
        print(message, file=self.stream, flush=True)

    def _label(self, text: str, code: str) -> str:
        if not self.color:
            return text
        return f"\033[{code}m{text}\033[0m"

    def show_status(self, state: str, detail: str = "") -> None:
        label = state.upper().replace("_", " ")
        suffix = f" — {detail}" if detail else ""
        self._write(self._label(f"[ASTRA] {label}", "35") + suffix)

    def show_transcript(self, text: str) -> None:
        self._write(self._label(f"> {text}", "33"))

    def show_event(self, message: str) -> None:
        self._write(f"  {message}")

    def show_error(self, message: str) -> None:
        self._write(self._label(f"  ! {message}", "31"))
