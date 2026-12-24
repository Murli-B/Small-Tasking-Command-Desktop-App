import unittest

from astra.demo import run_demo


class DemoTests(unittest.TestCase):
    def test_demo_runs_complete_flow_without_hardware(self):
        result = run_demo()

        self.assertEqual(result.music_starts, 1)
        self.assertEqual(result.music_stops, 1)
        self.assertEqual(result.final_state, "stopped")
        self.assertEqual(len(result.spoken), 2)
        self.assertIn("activate astra", result.output)
        self.assertIn("stop", result.output)
        self.assertIn("Background music started", result.output)
        self.assertEqual(result.output.count("[ASTRA] LISTENING — music playing"), 1)


if __name__ == "__main__":
    unittest.main()
