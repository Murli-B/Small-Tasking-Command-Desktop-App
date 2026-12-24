import unittest
from pathlib import Path

from astra.assistant import Assistant
from astra.config import Settings


class FakeRecognizer:
    def __init__(self, items, on_listen=None):
        self.items = iter(items)
        self.on_listen = on_listen
        self.closed = False
        self.calls = 0

    def listen(self):
        self.calls += 1
        if self.on_listen is not None:
            self.on_listen()
        try:
            item = next(self.items)
        except StopIteration:
            return "stop"
        if isinstance(item, Exception):
            raise item
        return item

    def close(self):
        self.closed = True


class FakeSpeaker:
    def __init__(self):
        self.spoken = []
        self.closed = False

    def speak(self, text):
        self.spoken.append(text)

    def close(self):
        self.closed = True


class FakeMusic:
    def __init__(self, fail_start=False):
        self.starts = 0
        self.stops = 0
        self.active = False
        self.fail_start = fail_start

    def start(self):
        self.starts += 1
        if self.fail_start:
            raise RuntimeError("no audio output")
        self.active = True

    def stop(self):
        self.stops += 1
        self.active = False

    def close(self):
        self.stop()


class FakeHud:
    def __init__(self):
        self.lines = []

    def show_status(self, state, detail=""):
        self.lines.append(("status", state, detail))

    def show_transcript(self, text):
        self.lines.append(("transcript", text))

    def show_event(self, message):
        self.lines.append(("event", message))

    def show_error(self, message):
        self.lines.append(("error", message))


class FakeEscapeListener:
    def __init__(self):
        self.callback = None
        self.stopped = False

    def start(self, callback):
        self.callback = callback
        return True

    def stop(self):
        self.stopped = True


class AssistantTests(unittest.TestCase):
    def make_assistant(self, recognizer, music=None, escape=None):
        speaker = FakeSpeaker()
        hud = FakeHud()
        settings = Settings(music_file=Path("music.mp3"))
        assistant = Assistant(
            settings,
            recognizer=recognizer,
            speaker=speaker,
            music_player=music,
            hud=hud,
            escape_listener=escape,
            sleep=lambda _: None,
        )
        return assistant, speaker, hud, settings

    def test_activation_greets_starts_music_and_stop_cleans_up(self):
        recognizer = FakeRecognizer(["activate astra", "stop"])
        music = FakeMusic()
        assistant, speaker, _, settings = self.make_assistant(recognizer, music)

        assistant.run()

        self.assertEqual(speaker.spoken, [settings.greeting, settings.stop_message])
        self.assertEqual(music.starts, 1)
        self.assertEqual(music.stops, 1)
        self.assertEqual(assistant.state, "stopped")
        self.assertTrue(recognizer.closed)
        self.assertTrue(speaker.closed)

    def test_unknown_speech_does_not_activate_music(self):
        recognizer = FakeRecognizer(["what is the weather", "stop"])
        music = FakeMusic()
        assistant, speaker, _, settings = self.make_assistant(recognizer, music)

        assistant.run()

        self.assertEqual(music.starts, 0)
        self.assertEqual(speaker.spoken, [settings.stop_message])

    def test_listening_error_recovers_and_continues(self):
        recognizer = FakeRecognizer([RuntimeError("microphone busy"), "stop"])
        assistant, _, hud, _ = self.make_assistant(recognizer)

        assistant.run()

        self.assertEqual(recognizer.calls, 2)
        self.assertTrue(any(line[0] == "error" for line in hud.lines))
        self.assertEqual(assistant.state, "stopped")

    def test_escape_callback_stops_the_loop_and_listener_is_closed(self):
        escape = FakeEscapeListener()
        recognizer = FakeRecognizer([""], on_listen=lambda: escape.callback())
        assistant, _, _, _ = self.make_assistant(recognizer, escape=escape)

        assistant.run()

        self.assertEqual(assistant.state, "stopped")
        self.assertTrue(escape.stopped)
        self.assertEqual(recognizer.calls, 1)

    def test_music_start_failure_still_allows_clean_stop(self):
        recognizer = FakeRecognizer(["activate", "stop"])
        music = FakeMusic(fail_start=True)
        assistant, _, hud, _ = self.make_assistant(recognizer, music)

        assistant.run()

        self.assertEqual(assistant.state, "stopped")
        self.assertEqual(music.stops, 1)
        self.assertTrue(any(line[0] == "error" for line in hud.lines))

    def test_iteration_limit_is_available_for_deterministic_tests(self):
        recognizer = FakeRecognizer(["activate"])
        assistant, _, _, _ = self.make_assistant(recognizer)

        assistant.run(max_iterations=1)

        self.assertEqual(recognizer.calls, 1)
        self.assertEqual(assistant.state, "stopped")


if __name__ == "__main__":
    unittest.main()
