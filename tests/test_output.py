import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from astra.output import FFplayMusicPlayer, PiperSpeaker


class FakeResult:
    def __init__(self, returncode=0, stderr=""):
        self.returncode = returncode
        self.stderr = stderr


class OutputTests(unittest.TestCase):
    def test_piper_generates_and_plays_a_temporary_wav(self):
        calls = []

        def runner(command, **kwargs):
            calls.append((command, kwargs))
            return FakeResult()

        with tempfile.TemporaryDirectory() as directory:
            model = Path(directory) / "hi_IN-pratham-medium.onnx"
            model.write_bytes(b"model")
            speaker = PiperSpeaker(model, runner=runner)
            speaker.speak("ASTRA active hai")

        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0][0][0], "piper")
        self.assertIn("--output_file", calls[0][0])
        self.assertEqual(calls[0][1]["input"], "ASTRA active hai")
        self.assertEqual(calls[1][0][:2], ["aplay", "-q"])

    def test_missing_piper_model_has_a_clear_error(self):
        speaker = PiperSpeaker(
            Path("does-not-exist.onnx"), runner=lambda *args, **kwargs: None
        )
        with self.assertRaisesRegex(FileNotFoundError, "Piper model not found"):
            speaker.speak("hello")

    def test_ffplay_uses_infinite_loop_and_stops_the_process(self):
        process = Mock()
        process.poll.return_value = None
        with tempfile.TemporaryDirectory() as directory:
            music = Path(directory) / "music.mp3"
            music.write_bytes(b"audio")
            with patch("astra.output.subprocess.Popen", return_value=process) as popen:
                player = FFplayMusicPlayer(music)
                player.start()
                player.start()

                self.assertEqual(popen.call_count, 1)
                command = popen.call_args.args[0]
                self.assertIn("-stream_loop", command)
                self.assertEqual(command[command.index("-stream_loop") + 1], "-1")
                player.stop()

        process.terminate.assert_called_once_with()
        process.wait.assert_called_once_with(timeout=2)
        self.assertIsNone(player.process)


if __name__ == "__main__":
    unittest.main()
