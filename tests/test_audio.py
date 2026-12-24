import tempfile
import unittest
from pathlib import Path

from astra.audio import WhisperRecognizer
from astra.config import Settings


class FakeCapture:
    def __init__(self, path):
        self.path = path

    def record(self):
        return self.path


class FakeSegment:
    def __init__(self, text):
        self.text = text


class FakeModel:
    def __init__(self):
        self.paths = []

    def transcribe(self, path, **kwargs):
        self.paths.append(path)
        return iter([FakeSegment(" activate "), FakeSegment(" astra ")]), None


class AudioTests(unittest.TestCase):
    def test_recognizer_transcribes_and_removes_temporary_clip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "clip.wav"
            path.write_bytes(b"test audio")
            model = FakeModel()
            settings = Settings(input_sample_rate=16_000, whisper_sample_rate=16_000)
            recognizer = WhisperRecognizer(
                settings,
                capture=FakeCapture(path),
                model=model,
            )

            transcript = recognizer.listen()

            self.assertEqual(transcript, "activate astra")
            self.assertEqual(model.paths, [str(path)])
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
