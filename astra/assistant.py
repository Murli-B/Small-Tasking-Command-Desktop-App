"""ASTRA's small, testable command-loop state machine."""

# Audio, model, and OS adapters have different exception hierarchies. Contain
# those failures at this boundary so one device error cannot skip cleanup.
# ruff: noqa: BLE001

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from typing import Protocol

from .commands import CommandKind, classify_command
from .config import Settings
from .hud import ConsoleHud

logger = logging.getLogger(__name__)


class Recognizer(Protocol):
    def listen(self) -> str: ...

    def close(self) -> None: ...


class Speaker(Protocol):
    def speak(self, text: str) -> None: ...

    def close(self) -> None: ...


class MusicPlayer(Protocol):
    def start(self) -> None: ...

    def stop(self) -> None: ...

    def close(self) -> None: ...


class EscapeListener(Protocol):
    def start(self, callback: Callable[[], None]) -> bool: ...

    def stop(self) -> None: ...


class Assistant:
    """Coordinate listening, activation, music, and safe shutdown.

    Components are injected so tests and demo mode never need a microphone,
    speaker, model download, or audio player.
    """

    def __init__(
        self,
        settings: Settings,
        recognizer: Recognizer,
        speaker: Speaker,
        music_player: MusicPlayer | None = None,
        *,
        hud: ConsoleHud | None = None,
        escape_listener: EscapeListener | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.settings = settings
        self.recognizer = recognizer
        self.speaker = speaker
        self.music_player = music_player
        self.hud = hud or ConsoleHud()
        self.escape_listener = escape_listener
        self._sleep = sleep
        self._stop_event = threading.Event()
        self._state = "idle"
        self._last_status: tuple[str, str] | None = None
        self._music_active = False
        self._music_cleanup_needed = False

    @property
    def state(self) -> str:
        return self._state

    @property
    def music_active(self) -> bool:
        return self._music_active

    def request_stop(self) -> None:
        """Thread-safe entry point used by the ESC listener."""

        self._stop_event.set()

    def _set_state(self, state: str, detail: str = "") -> None:
        self._state = state
        status = (state, detail)
        if status == self._last_status:
            return
        self._last_status = status
        self.hud.show_status(state, detail)

    def _activate(self) -> None:
        if self._music_active:
            self.hud.show_event("ASTRA is already active")
            return

        self._set_state("greeting")
        try:
            self.speaker.speak(self.settings.greeting)
        except Exception as exc:
            # A TTS failure should not prevent the rest of the command loop from
            # being diagnosed and stopped.
            logger.error("Speech output failed: %s", exc)
            self.hud.show_error(f"Speech output failed: {exc}")

        if self.music_player is not None:
            self._music_cleanup_needed = True
            try:
                self.music_player.start()
                self._music_active = True
                self.hud.show_event("Background music started (looping)")
            except Exception as exc:
                logger.error("Music playback failed: %s", exc)
                self.hud.show_error(f"Music playback failed: {exc}")

        detail = "music playing" if self._music_active else "ready for commands"
        self._set_state("listening", detail)

    def _stop_music(self) -> None:
        if self.music_player is not None and self._music_cleanup_needed:
            try:
                self.music_player.stop()
            except Exception as exc:
                logger.error("Could not stop music cleanly: %s", exc)
                self.hud.show_error(f"Could not stop music cleanly: {exc}")
        self._music_active = False
        self._music_cleanup_needed = False

    def _stop(self) -> None:
        self._set_state("stopping")
        try:
            self.speaker.speak(self.settings.stop_message)
        except Exception as exc:
            logger.error("Stop speech failed: %s", exc)
            self.hud.show_error(f"Stop speech failed: {exc}")
        self._stop_music()
        self._stop_event.set()

    def _close_resource(self, resource) -> None:
        close = getattr(resource, "close", None)
        if close is None:
            return
        try:
            close()
        except Exception as exc:
            logger.error("Resource cleanup failed: %s", exc)

    def _shutdown(self) -> None:
        self._stop_event.set()
        self._stop_music()
        self._close_resource(self.speaker)
        self._close_resource(self.recognizer)

    def run(self, max_iterations: int | None = None) -> None:
        """Run until stop/ESC/Ctrl+C.

        max_iterations is intended for deterministic tests.  Normal CLI use
        leaves it unset and listens continuously.
        """

        self._stop_event.clear()
        self._last_status = None
        iterations = 0
        self._set_state("starting")
        if self.escape_listener is not None:
            try:
                started = self.escape_listener.start(self.request_stop)
                if started is False:
                    self.hud.show_event(
                        "ESC listener unavailable; use 'stop' or Ctrl+C"
                    )
            except Exception as exc:
                logger.error("ESC listener failed: %s", exc)
                self.hud.show_error(f"ESC listener unavailable: {exc}")

        try:
            while not self._stop_event.is_set():
                if max_iterations is not None and iterations >= max_iterations:
                    break
                iterations += 1
                detail = "music playing" if self._music_active else "ready"
                self._set_state("listening", detail)
                try:
                    raw_transcript = self.recognizer.listen()
                    transcript = (
                        raw_transcript
                        if isinstance(raw_transcript, str)
                        else str(raw_transcript or "")
                    )
                except Exception as exc:
                    logger.error("Listening failed: %s", exc)
                    self.hud.show_error(f"Listening failed: {exc}; trying again")
                    self._sleep(0.2)
                    continue

                command = classify_command(
                    transcript,
                    wake_words=self.settings.wake_words,
                    stop_words=self.settings.stop_words,
                )
                if transcript.strip():
                    self.hud.show_transcript(transcript)
                else:
                    self.hud.show_event("No speech detected")

                if command.kind is CommandKind.STOP:
                    self._stop()
                    break
                if command.kind is CommandKind.WAKE:
                    self._activate()
        except KeyboardInterrupt:
            self.hud.show_event("Interrupted with Ctrl+C")
        finally:
            if self.escape_listener is not None:
                try:
                    self.escape_listener.stop()
                except Exception as exc:
                    logger.error("ESC listener cleanup failed: %s", exc)
            self._shutdown()
            self._set_state("stopped")
