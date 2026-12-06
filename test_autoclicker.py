import math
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
from core.humanizer import (
    apply_coordinate_jitter,
    generate_bezier_path,
    random_hold_duration,
    apply_delay_jitter,
)
from core.window_utils import color_matches, is_target_window_focused
from core.hotkey_listener import parse_hotkey_string, resolve_hold_vk
from core.macro_runner import MacroRunner, step_delay_to_seconds
from gui.widgets.key_capture import qt_key_event_to_string
from PyQt6.QtCore import Qt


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

        mock_combo.assert_any_call(["ctrl", "c"], tap_duration=0.02)
        mock_tap.assert_called_once_with("enter", duration=0.02)
        mock_combo.assert_any_call(["ctrl", "shift", "v"], tap_duration=0.02)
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
        mock_click.assert_any_call("left", "click", -100, 200, hold_duration=0.0)
        mock_click.assert_any_call("right", "double_click", 300, 400, hold_duration=0.0)
        self.assertAlmostEqual(recorded_sleeps[0], 0.02)  # clamped up to safety_limit_ms=20ms
        self.assertAlmostEqual(recorded_sleeps[1], 0.05)

    def test_humanizer_jitter_and_bezier(self):
        """Validates coordinate jitter stays within radius and Bezier path ends at exact target."""
        for _ in range(50):
            jx, jy = apply_coordinate_jitter(100, 200, 10)
            self.assertLessEqual(math.hypot(jx - 100, jy - 200), 10.5)

        self.assertEqual(apply_coordinate_jitter(100, 200, 0), (100, 200))

        path = generate_bezier_path(0, 0, 500, 300, steps=15)
        self.assertEqual(len(path), 15)
        self.assertEqual(path[-1], (500, 300))

        hold = random_hold_duration(35, 95)
        self.assertGreaterEqual(hold, 0.035)
        self.assertLessEqual(hold, 0.095)

        jittered = apply_delay_jitter(1.0, 20.0)
        self.assertGreaterEqual(jittered, 0.8)
        self.assertLessEqual(jittered, 1.2)

    def test_window_utils_color_and_focus(self):
        """Validates RGB tolerance matching and foreground window matching."""
        self.assertTrue(color_matches((100, 150, 200), (110, 145, 205), tolerance=15))
        self.assertFalse(color_matches((100, 150, 200), (120, 150, 200), tolerance=15))

        with patch("core.window_utils.get_foreground_window_info", return_value={
            "hwnd": 123, "title": "Sem título - Bloco de Notas", "process_name": "notepad.exe"
        }):
            self.assertTrue(is_target_window_focused("notepad.exe"))
            self.assertTrue(is_target_window_focused("NOTEPAD"))
            self.assertTrue(is_target_window_focused("Bloco de Notas"))
            self.assertFalse(is_target_window_focused("chrome.exe"))

    @patch("core.executor.is_target_window_focused", return_value=False)
    def test_executor_blocks_when_target_app_unfocused(self, _mock_focus):
        """Validates executor waits when target application is not focused."""
        executor = AutoClickerExecutor()
        executor.configure({
            "humanization_config": {"target_app_enabled": True, "target_app": "jogo.exe"}
        })
        with patch.object(executor, "_sleep_interruptible", return_value=False) as mock_sleep:
            self.assertFalse(executor._check_conditions_ready())
            mock_sleep.assert_called_once_with(0.15)

    @patch("core.executor.get_pixel_rgb", return_value=(100, 100, 100))
    def test_executor_pixel_trigger_match_and_change(self, _mock_rgb):
        """Validates pixel color trigger for both 'match' and 'change' modes."""
        executor = AutoClickerExecutor()
        executor.configure({
            "humanization_config": {
                "pixel_trigger_enabled": True,
                "pixel_x": 10,
                "pixel_y": 20,
                "pixel_rgb": [105, 95, 100],
                "pixel_tolerance": 10,
                "pixel_mode": "match",
            }
        })
        with patch.object(executor, "_sleep_interruptible", return_value=False):
            self.assertTrue(executor._check_conditions_ready())

            # Same color in 'change' mode should NOT trigger yet
            executor.settings["humanization_config"]["pixel_mode"] = "change"
            self.assertFalse(executor._check_conditions_ready())

    def test_profile_manager_crud(self):
        """Validates named profile listing, duplication, renaming, and deletion."""
        profiles_dir = os.path.join(self.test_dir, "profiles")
        path = ProfileManager.get_profile_path(profiles_dir, "Jogo: RPG/1")
        self.assertTrue(path.endswith("Jogo RPG1.json"))

        self.assertTrue(ProfileManager.save_profile(path, {"mode": "points"}))
        self.assertEqual(ProfileManager.list_profiles(profiles_dir), ["Jogo RPG1"])

        self.assertTrue(ProfileManager.duplicate_profile(profiles_dir, "Jogo RPG1", "Backup"))
        self.assertEqual(ProfileManager.list_profiles(profiles_dir), ["Backup", "Jogo RPG1"])

        self.assertTrue(ProfileManager.rename_profile(profiles_dir, "Backup", "Farm"))
        self.assertEqual(ProfileManager.list_profiles(profiles_dir), ["Farm", "Jogo RPG1"])

        self.assertTrue(ProfileManager.delete_profile(profiles_dir, "Farm"))
        self.assertEqual(ProfileManager.list_profiles(profiles_dir), ["Jogo RPG1"])

    def test_hotkey_parsing_and_hold_vk(self):
        """Validates custom hotkey string parsing and Hold-to-Click VK resolution."""
        self.assertEqual(parse_hotkey_string("F6"), ([], 0x75))
        self.assertEqual(parse_hotkey_string("Ctrl+Shift+A"), (["ctrl", "shift"], 0x41))
        self.assertEqual(resolve_hold_vk("mouse_x1"), 0x05)
        self.assertEqual(resolve_hold_vk("mouse_x2"), 0x06)

        with self.assertRaises(ValueError):
            parse_hotkey_string("InvalidMod+F6")

    def test_executor_stats_counters(self):
        """Validates actions and cycles counter tracking in AutoClickerExecutor."""
        executor = AutoClickerExecutor()
        executor._record_action(cycle_done=False)
        executor._record_action(cycle_done=True)
        self.assertEqual(executor._actions_count, 2)
        self.assertEqual(executor._cycles_count, 1)

    def test_macro_delay_units(self):
        """Validates macro step delay unit conversions (ms, s, min)."""
        self.assertAlmostEqual(step_delay_to_seconds(250, "ms"), 0.25)
        self.assertAlmostEqual(step_delay_to_seconds(2, "s"), 2.0)
        self.assertAlmostEqual(step_delay_to_seconds(1.5, "min"), 90.0)

    @patch.object(WindowsInputSimulator, "send_combination")
    @patch.object(WindowsInputSimulator, "tap_key")
    def test_macro_runner_steps_and_antidetect(self, mock_tap, mock_combo):
        """Validates MacroRunner dispatches single keys, combinations, units, and anti-detect hold time."""
        import threading
        runner = MacroRunner()
        stop_evt = threading.Event()
        waits = []
        stop_evt.wait = lambda sec: (waits.append(sec) or False)

        macro = {
            "name": "Combo Teste",
            "anti_detect_enabled": True,
            "delay_jitter_pct": 10,
            "hold_min_ms": 40,
            "hold_max_ms": 60,
            "steps": [
                {"key": "q", "delay": 100, "unit": "ms"},
                {"key": "ctrl+e", "delay": 1, "unit": "s"},
            ],
        }
        runner.execute_steps_once(macro, stop_evt, safety_limit_ms=10)

        self.assertEqual(mock_tap.call_count, 1)
        self.assertEqual(mock_tap.call_args.args[0], "q")
        hold_used = mock_tap.call_args.kwargs["duration"]
        self.assertGreaterEqual(hold_used, 0.04)
        self.assertLessEqual(hold_used, 0.06)

        self.assertEqual(mock_combo.call_count, 1)
        self.assertEqual(mock_combo.call_args.args[0], ["ctrl", "e"])
        self.assertEqual(len(waits), 2)
        self.assertGreaterEqual(waits[0], 0.09)
        self.assertLessEqual(waits[0], 0.11)
        self.assertGreaterEqual(waits[1], 0.9)
        self.assertLessEqual(waits[1], 1.1)

    def test_qt_key_capture_mapping(self):
        """Validates Qt key press conversion to normalized key/combination strings."""
        self.assertEqual(qt_key_event_to_string(Qt.Key.Key_F2, Qt.KeyboardModifier.NoModifier), "F2")
        self.assertEqual(
            qt_key_event_to_string(Qt.Key.Key_E, Qt.KeyboardModifier.ControlModifier),
            "Ctrl+e",
        )
        self.assertEqual(
            qt_key_event_to_string(
                Qt.Key.Key_V,
                Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier,
            ),
            "Ctrl+Shift+v",
        )
        self.assertEqual(qt_key_event_to_string(Qt.Key.Key_Space, Qt.KeyboardModifier.NoModifier), "space")
        self.assertIsNone(qt_key_event_to_string(Qt.Key.Key_Control, Qt.KeyboardModifier.ControlModifier))


if __name__ == "__main__":
    unittest.main()
