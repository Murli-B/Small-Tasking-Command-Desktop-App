"""A hardware-free demonstration of ASTRA's documented command flow."""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path

from .assistant import Assistant
from .config import Settings
from .hud import ConsoleHud


class ScriptedRecognizer:
    def __init__(self, transcripts: tuple[str, ...]) -> None:
        self._transcripts = iter(transcripts)

    def listen(self) -> str:
        return next(self._transcripts, "")

    def close(self) -> None:
        pass


class DemoSpeaker:
    def __init__(self) -> None:
        self.spoken: list[str] = []

    def speak(self, text: str) -> None:
        self.spoken.append(text)

    def close(self) -> None:
        pass


class DemoMusicPlayer:
    def __init__(self) -> None:
        self.active = False
        self.starts = 0
        self.stops = 0

    def start(self) -> None:
        self.active = True
        self.starts += 1

    def stop(self) -> None:
        if self.active:
            self.stops += 1
        self.active = False

    def close(self) -> None:
        self.stop()


@dataclass(frozen=True)
class DemoResult:
    output: str
    spoken: tuple[str, ...]
    music_starts: int
    music_stops: int
    final_state: str


def run_demo() -> DemoResult:
    """Run activation and stop using scripted transcripts, not real audio."""

    output = io.StringIO()
    speaker = DemoSpeaker()
    music = DemoMusicPlayer()
    assistant = Assistant(
        Settings(music_file=Path("demo.mp3")),
        recognizer=ScriptedRecognizer(("activate astra", "stop")),
        speaker=speaker,
        music_player=music,
        hud=ConsoleHud(output, color=False),
        sleep=lambda _: None,
    )
    assistant.run()
    return DemoResult(
        output=output.getvalue(),
        spoken=tuple(speaker.spoken),
        music_starts=music.starts,
        music_stops=music.stops,
        final_state=assistant.state,
    )
