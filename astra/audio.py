"""Microphone capture and faster-whisper speech recognition.

Heavy audio dependencies are imported only when the real runtime is used.  The
rest of the project, including demo mode and tests, remains dependency-free.
"""

from __future__ import annotations

import subprocess
import tempfile
import wave
from pathlib import Path

from .config import Settings


class AudioCapture:
    """Record a short mono WAV file through PortAudio/sounddevice."""

    def __init__(
        self,
        sample_rate: int = 48_000,
        duration: float = 3.0,
        device: str | int | None = None,
    ) -> None:
        self.sample_rate = sample_rate
        self.duration = duration
        self.device = device

    def record(self) -> Path:
        try:
            import numpy as np
            import sounddevice as sd
        except ImportError as exc:
            raise RuntimeError(
                "NumPy and sounddevice are required for microphone input; "
                "install the voice extra"
            ) from exc

        frames = max(1, round(self.sample_rate * self.duration))
        try:
            audio = sd.rec(
                frames,
                samplerate=self.sample_rate,
                channels=1,
                dtype="int16",
                device=self.device,
            )
            sd.wait()
            audio = np.asarray(audio, dtype=np.int16)
        except Exception as exc:
            raise RuntimeError(f"Microphone recording failed: {exc}") from exc

        with tempfile.NamedTemporaryFile(
            prefix="astra-mic-", suffix=".wav", delete=False
        ) as handle:
            path = Path(handle.name)
        try:
            with wave.open(str(path), "wb") as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(self.sample_rate)
                wav_file.writeframes(audio.tobytes())
        except Exception:
            path.unlink(missing_ok=True)
            raise
        return path


def convert_wav(
    source: Path,
    destination: Path,
    sample_rate: int = 16_000,
    executable: str = "ffmpeg",
) -> None:
    """Convert captured audio to the mono rate expected by Whisper."""

    command = [
        executable,
        "-nostdin",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(source),
        "-ar",
        str(sample_rate),
        "-ac",
        "1",
        str(destination),
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise RuntimeError("FFmpeg is required to convert microphone audio") from exc
    if result.returncode != 0:
        detail = result.stderr.strip() or "unknown FFmpeg error"
        raise RuntimeError(f"FFmpeg audio conversion failed: {detail}")


class WhisperRecognizer:
    """Record, convert, and transcribe one audio clip at a time."""

    def __init__(
        self,
        settings: Settings,
        capture: AudioCapture | None = None,
        model=None,
    ) -> None:
        self.settings = settings
        capture_device: str | int | None = settings.audio_device
        if isinstance(capture_device, str) and capture_device.isdigit():
            capture_device = int(capture_device)
        self.capture = capture or AudioCapture(
            sample_rate=settings.input_sample_rate,
            duration=settings.record_seconds,
            device=capture_device,
        )
        self._model = model
        if self._model is None:
            self._load_model()

    def _load_model(self) -> None:
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError(
                "faster-whisper is required for speech recognition; "
                "install the voice extra"
            ) from exc
        try:
            self._model = WhisperModel(
                self.settings.whisper_model_size,
                device=self.settings.whisper_device,
                compute_type=self.settings.whisper_compute_type,
            )
        except Exception as exc:
            raise RuntimeError(
                f"Could not load Whisper model {self.settings.whisper_model_size!r}: "
                f"{exc}"
            ) from exc

    def listen(self) -> str:
        raw_path: Path | None = None
        converted_path: Path | None = None
        try:
            raw_path = self.capture.record()
            converted_path = raw_path
            if self.settings.input_sample_rate != self.settings.whisper_sample_rate:
                converted_path = raw_path.with_name(f"{raw_path.stem}-16k.wav")
                convert_wav(
                    raw_path,
                    converted_path,
                    sample_rate=self.settings.whisper_sample_rate,
                )
            if self._model is None:
                self._load_model()
            segments, _ = self._model.transcribe(
                str(converted_path),
                language=self.settings.whisper_language,
                beam_size=1,
                vad_filter=True,
            )
            return " ".join(
                segment.text.strip()
                for segment in segments
                if segment.text and segment.text.strip()
            ).strip()
        finally:
            paths = {raw_path, converted_path}
            for path in paths:
                if path is not None:
                    path.unlink(missing_ok=True)

    def close(self) -> None:
        self._model = None
