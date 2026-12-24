import io
import unittest
from contextlib import redirect_stdout

from astra.cli import main


class CliTests(unittest.TestCase):
    def test_demo_command_is_available_without_optional_dependencies(self):
        output = io.StringIO()
        with redirect_stdout(output):
            result = main(["--demo"])

        self.assertEqual(result, 0)
        self.assertIn("Demo complete", output.getvalue())
        self.assertIn("activate astra", output.getvalue())

    def test_music_options_are_mutually_exclusive(self):
        with self.assertRaises(SystemExit):
            main(["--music", "one.mp3", "--no-music"])


if __name__ == "__main__":
    unittest.main()
