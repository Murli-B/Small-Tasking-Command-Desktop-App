"""Optional ESC-key listener for the real ASTRA runtime."""

from __future__ import annotations

from collections.abc import Callable


class EscapeListener:
    """Run pynput's keyboard listener in its own background thread."""

    def __init__(self) -> None:
        self._listener = None
        self._keyboard = None
        self._callback: Callable[[], None] | None = None

    def start(self, callback: Callable[[], None]) -> bool:
        """Start listening; return False when pynput is not installed."""

        try:
            from pynput import keyboard
        except ImportError:
            return False

        self._keyboard = keyboard
        self._callback = callback
        self._listener = keyboard.Listener(on_press=self._on_press)
        self._listener.daemon = True
        self._listener.start()
        return True

    def _on_press(self, key) -> None:
        if (
            self._keyboard is not None
            and key == self._keyboard.Key.esc
            and self._callback is not None
        ):
            self._callback()

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.stop()
            self._listener = None
        self._callback = None
