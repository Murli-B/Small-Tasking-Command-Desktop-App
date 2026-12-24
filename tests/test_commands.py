import unittest

from astra.commands import CommandKind, classify_command, normalize_text


class CommandTests(unittest.TestCase):
    def test_normalizes_case_punctuation_and_whitespace(self):
        self.assertEqual(normalize_text("  Activate,   ASTRA! "), "activate astra")

    def test_activate_astra_is_a_wake_command(self):
        command = classify_command("Please activate Astra now")
        self.assertIs(command.kind, CommandKind.WAKE)

    def test_short_activate_word_is_supported(self):
        self.assertIs(classify_command("activate").kind, CommandKind.WAKE)

    def test_stop_is_checked_before_wake(self):
        self.assertIs(
            classify_command("activate astra but stop").kind,
            CommandKind.STOP,
        )

    def test_stop_astra_and_exit_astra_are_supported(self):
        self.assertIs(classify_command("stop astra").kind, CommandKind.STOP)
        self.assertIs(classify_command("exit astra").kind, CommandKind.STOP)

    def test_inactive_does_not_trigger_activate_substring(self):
        self.assertIs(classify_command("inactive").kind, CommandKind.IGNORE)

    def test_empty_and_unknown_speech_are_ignored(self):
        self.assertIs(classify_command("").kind, CommandKind.IGNORE)
        self.assertIs(classify_command("what is the weather").kind, CommandKind.IGNORE)


if __name__ == "__main__":
    unittest.main()
