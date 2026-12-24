import unittest
from pathlib import Path

from astra.config import Settings


class SettingsTests(unittest.TestCase):
    def test_defaults_match_the_documented_prototype(self):
        settings = Settings()
        self.assertEqual(settings.record_seconds, 3.0)
        self.assertEqual(settings.whisper_model_size, "tiny")
        self.assertEqual(settings.input_sample_rate, 48_000)
        self.assertEqual(settings.whisper_sample_rate, 16_000)
        self.assertEqual(
            settings.piper_model,
            Path("models/hi_IN-pratham-medium.onnx"),
        )

    def test_environment_overrides_are_applied(self):
        settings = Settings.from_env(
            {
                "ASTRA_RECORD_SECONDS": "1.5",
                "ASTRA_WHISPER_MODEL": "base",
                "ASTRA_AUDIO_DEVICE": "2",
                "ASTRA_MUSIC_FILE": "",
                "ASTRA_WAKE_WORDS": "hello astra, activate",
            }
        )
        self.assertEqual(settings.record_seconds, 1.5)
        self.assertEqual(settings.whisper_model_size, "base")
        self.assertEqual(settings.audio_device, "2")
        self.assertIsNone(settings.music_file)
        self.assertEqual(settings.wake_words, ("hello astra", "activate"))

    def test_custom_messages_stop_words_and_piper_config_are_loaded(self):
        settings = Settings.from_env(
            {
                "ASTRA_STOP_WORDS": "stop,quit astra",
                "ASTRA_GREETING": "Hello from ASTRA",
                "ASTRA_STOP_MESSAGE": "Goodbye",
                "ASTRA_PIPER_CONFIG": "models/custom-voice.onnx.json",
            }
        )
        self.assertEqual(settings.stop_words, ("stop", "quit astra"))
        self.assertEqual(settings.greeting, "Hello from ASTRA")
        self.assertEqual(settings.stop_message, "Goodbye")
        self.assertEqual(settings.piper_config, Path("models/custom-voice.onnx.json"))

    def test_invalid_numeric_environment_value_is_actionable(self):
        with self.assertRaisesRegex(ValueError, "ASTRA_RECORD_SECONDS"):
            Settings.from_env({"ASTRA_RECORD_SECONDS": "three"})

    def test_non_positive_recording_length_is_rejected(self):
        with self.assertRaises(ValueError):
            Settings(record_seconds=0)

    def test_non_finite_recording_length_is_rejected(self):
        with self.assertRaises(ValueError):
            Settings(record_seconds=float("nan"))


if __name__ == "__main__":
    unittest.main()
