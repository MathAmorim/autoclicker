import os
import sys
import shutil
import tempfile
import unittest
from unittest.mock import patch

# Allow importing modules the same way src/main.py does
SRC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from core.input_simulator import get_vk_code, get_scan_code, WindowsInputSimulator
from core.profile_manager import ProfileManager
from core.executor import AutoClickerExecutor


class TestAutoClickerCore(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def test_key_mappings(self):
        """Validates that key name resolution returns correct Windows VK codes."""
        self.assertEqual(get_vk_code('a'), 0x41)
        self.assertEqual(get_vk_code('ctrl'), 0x11)
        self.assertEqual(get_vk_code('enter'), 0x0D)
        self.assertEqual(get_vk_code('caps_lock'), 0x14)
        self.assertEqual(get_vk_code('space'), 0x20)

        # Case-insensitivity and whitespace trim
        self.assertEqual(get_vk_code('  SPACE  '), 0x20)
        self.assertEqual(get_vk_code('SHIFT'), 0x10)

        with self.assertRaises(ValueError):
            get_vk_code('chave_inexistente_123')

    def test_scan_code_translation(self):
        """Validates that VK codes translate to valid scan codes on Windows."""
        vk_a = get_vk_code('a')
        scan_a = get_scan_code(vk_a)
        self.assertGreaterEqual(scan_a, 0)

    def test_profile_manager(self):
        """Validates profile manager saving, loading, and formatting."""
        profile_path = os.path.join(self.test_dir, "test_profile.json")

        test_data = {
            "mode": "mouse",
            "time_config": {
                "interval_type": "fixed",
                "interval_ms": 250,
                "safety_limit_ms": 25
            },
            "mouse_config": {
                "button": "right",
                "action": "double_click",
                "location_type": "fixed",
                "coords": [-500, 300]
            }
        }

        self.assertTrue(ProfileManager.save_profile(profile_path, test_data))
        self.assertTrue(os.path.exists(profile_path))

        loaded_data = ProfileManager.load_profile(profile_path)
        self.assertIsNotNone(loaded_data)
        self.assertEqual(loaded_data["mode"], "mouse")
        self.assertEqual(loaded_data["time_config"]["safety_limit_ms"], 25)
        self.assertEqual(loaded_data["mouse_config"]["coords"], [-500, 300])

    def test_profile_manager_relative_filename(self):
        """Validates saving a profile with a bare filename (no parent directory)."""
        prev_cwd = os.getcwd()
        try:
            os.chdir(self.test_dir)
            self.assertTrue(ProfileManager.save_profile("bare_profile.json", {"mode": "mouse"}))
            self.assertTrue(os.path.exists(os.path.join(self.test_dir, "bare_profile.json")))
        finally:
            os.chdir(prev_cwd)

    def test_simulator_cursor_pos(self):
        """Validates that cursor position API returns integer coordinates (including negative multi-monitor)."""
        x, y = WindowsInputSimulator.get_cursor_position()
        self.assertIsInstance(x, int)
        self.assertIsInstance(y, int)

    def test_executor_restrict_to_monitor_snapshot(self):
        """Validates thread-safe monitor clamping using snapshotted bounds, including negative coords."""
        executor = AutoClickerExecutor()
        executor.configure({
            "monitor_bounds": {"x": -1920, "y": 0, "width": 1920, "height": 1080}
        })

        self.assertEqual(executor._restrict_to_monitor(-500, 500), (-500, 500))
        self.assertEqual(executor._restrict_to_monitor(-2500, -100), (-1920, 0))
        self.assertEqual(executor._restrict_to_monitor(100, 2000), (-1, 1079))

        executor.configure({"monitor_bounds": None})
        self.assertEqual(executor._restrict_to_monitor(-2500, 2000), (-2500, 2000))

    def test_executor_safety_limit(self):
        """Validates configurable safety_limit_ms with a 1ms minimum floor."""
        executor = AutoClickerExecutor()
        executor.configure({"time_config": {"safety_limit_ms": 50}})
        self.assertAlmostEqual(executor._get_safety_limit_sec(), 0.05)

        executor.configure({"time_config": {"safety_limit_ms": 0}})
        self.assertAlmostEqual(executor._get_safety_limit_sec(), 0.001)

    @patch.object(WindowsInputSimulator, "send_combination")
    @patch.object(WindowsInputSimulator, "tap_key")
    def test_executor_keyboard_sequence_combinations(self, mock_tap, mock_combo):
        """Validates that keyboard sequences dispatch '+' steps to send_combination and single keys to tap_key."""
        executor = AutoClickerExecutor()
        executor.configure({
            "mode": "keyboard",
            "time_config": {"interval_type": "fixed", "unit": "ms", "interval_ms": 10, "safety_limit_ms": 5},
            "key_config": {
                "action_type": "sequence",
                "keys": [
                    {"key": "ctrl+c", "delay": 5},
                    {"key": "enter", "delay": 5},
                    {"key": "ctrl + shift + v", "delay": 5},
                ]
            }
        })

        # Stop after the first full sequence iteration via _sleep_interruptible
        call_count = 0
        def fake_sleep(_seconds):
            nonlocal call_count
            call_count += 1
            return call_count >= 4  # 3 step sleeps + 1 loop sleep

        with patch.object(executor, "_sleep_interruptible", side_effect=fake_sleep):
            executor._run_keyboard_loop()

        mock_combo.assert_any_call(["ctrl", "c"])
        mock_tap.assert_called_once_with("enter")
        mock_combo.assert_any_call(["ctrl", "shift", "v"])
        self.assertEqual(mock_combo.call_count, 2)

    @patch.object(WindowsInputSimulator, "click_mouse")
    def test_executor_points_once_and_safety_limit(self, mock_click):
        """Validates points loop respects 'once' mode, negative coords, and safety_limit_ms."""
        executor = AutoClickerExecutor()
        executor.configure({
            "mode": "points",
            "time_config": {"safety_limit_ms": 20},
            "points_config": {
                "loop_mode": "once",
                "points": [
                    {"name": "P1", "x": -100, "y": 200, "button": "left", "action": "click", "delay": 1, "unit": "ms"},
                    {"name": "P2", "x": 300, "y": 400, "button": "right", "action": "double_click", "delay": 50, "unit": "ms"},
                ]
            }
        })

        recorded_sleeps = []
        def fake_sleep(seconds):
            recorded_sleeps.append(seconds)
            return False

        with patch.object(executor, "_sleep_interruptible", side_effect=fake_sleep):
            executor._run_points_loop()

        self.assertEqual(mock_click.call_count, 2)
        mock_click.assert_any_call("left", "click", -100, 200)
        mock_click.assert_any_call("right", "double_click", 300, 400)
        self.assertAlmostEqual(recorded_sleeps[0], 0.02)  # clamped up to safety_limit_ms=20ms
        self.assertAlmostEqual(recorded_sleeps[1], 0.05)


if __name__ == "__main__":
    unittest.main()
