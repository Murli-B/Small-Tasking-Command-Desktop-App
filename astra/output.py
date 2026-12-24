"""Hindi text-to-speech and background-music output adapters."""

from __future__ import annotations

import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path


class PiperSpeaker:
    """Generate speech with the Piper CLI and play it through ALSA."""

    def __init__(
        self,
        model_path: Path,
        config_path: Path | None = None,
        piper_executable: str = "piper",
        player_executable: str = "aplay",
        runner: Callable = subprocess.run,
    ) -> None:
        self.model_path = Path(model_path)
        self.config_path = config_path
        self.piper_executable = piper_executable
        self.player_executable = player_executable
        self._runner = runner

    def speak(self, text: str) -> None:
        if not self.model_path.is_file():
            raise FileNotFoundError(
                f"Piper model not found: {self.model_path}. "
                "Set ASTRA_PIPER_MODEL to hi_IN-pratham-medium.onnx."
            )
        with tempfile.TemporaryDirectory(prefix="astra-tts-") as directory:
            output_path = Path(directory) / "speech.wav"
            command = [
                self.piper_executable,
                "--model",
                str(self.model_path),
                "--output_file",
                str(output_path),
            ]
            if self.config_path is not None:
                command.extend(["--config", str(self.config_path)])
            try:
                result = self._runner(
                    command,
                    input=text,
                    text=True,
                    capture_output=True,
                    check=False,
                    timeout=60,
                )
            except FileNotFoundError as exc:
                raise RuntimeError(
                    "Piper CLI was not found; install piper-tts"
                ) from exc
            if result.returncode != 0:
                detail = result.stderr.strip() or "unknown Piper error"
                raise RuntimeError(f"Piper speech generation failed: {detail}")
            try:
                played = self._runner(
                    [self.player_executable, "-q", str(output_path)],
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=60,
                )
            except FileNotFoundError as exc:
                raise RuntimeError("aplay was not found; install alsa-utils") from exc
            if played.returncode != 0:
                detail = played.stderr.strip() or "unknown audio player error"
                raise RuntimeError(f"Could not play generated speech: {detail}")

    def close(self) -> None:
        """Piper creates a temporary file per utterance, so there is no handle."""


class FFplayMusicPlayer:
    """Play a user-supplied audio file on repeat until explicitly stopped."""

    def __init__(self, music_path: Path, executable: str = "ffplay") -> None:
        self.music_path = Path(music_path)
        self.executable = executable
        self.process: subprocess.Popen | None = None

    @property
    def is_running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def start(self) -> None:
        if self.is_running:
            return
        if not self.music_path.is_file():
            raise FileNotFoundError(
                f"Music file not found: {self.music_path}. "
                "Set ASTRA_MUSIC_FILE or use --no-music."
            )
        command = [
            self.executable,
            "-nodisp",
            "-autoexit",
            "-loglevel",
            "error",
            "-stream_loop",
            "-1",
            str(self.music_path),
        ]
        try:
            self.process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except FileNotFoundError as exc:
            raise RuntimeError("ffplay was not found; install ffmpeg") from exc

    def stop(self) -> None:
        process, self.process = self.process, None
        if process is None or process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

    def close(self) -> None:
        self.stop()
