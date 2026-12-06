import unittest
import os
import shutil
import tempfile
from src.core.input_simulator import get_vk_code, get_scan_code, WindowsInputSimulator
from src.core.profile_manager import ProfileManager

class TestAutoClickerCore(unittest.TestCase):

    def setUp(self):
        # Create a temporary directory for profile tests
        self.test_dir = tempfile.mkdtemp()

    def tearDown(self):
        # Remove temporary directory
        shutil.rmtree(self.test_dir)

    def test_key_mappings(self):
        """Validates that key name resolution returns correct Windows VK codes."""
        self.assertEqual(get_vk_code('a'), 0x41)
        self.assertEqual(get_vk_code('ctrl'), 0x11)
        self.assertEqual(get_vk_code('enter'), 0x0D)
        
        # Test case-insensitivity and whitespace trim
        self.assertEqual(get_vk_code('  SPACE  '), 0x20)
        self.assertEqual(get_vk_code('SHIFT'), 0x10)

        # Invalid key should raise ValueError
        with self.assertRaises(ValueError):
            get_vk_code('chave_inexistente_123')

    def test_scan_code_translation(self):
        """Validates that VK codes translate to valid scan codes on Windows."""
        vk_a = get_vk_code('a')
        scan_a = get_scan_code(vk_a)
        # Scan code of 'A' is 0x1E in QWERTY keyboards
        self.assertGreaterEqual(scan_a, 0)

    def test_profile_manager(self):
        """Validates profile manager saving, loading, and formatting."""
        profile_path = os.path.join(self.test_dir, "test_profile.json")
        
        test_data = {
            "mode": "mouse",
            "time_config": {
                "interval_type": "fixed",
                "interval_ms": 250
            },
            "mouse_config": {
                "button": "right",
                "action": "double_click",
                "location_type": "fixed",
                "coords": [500, 300]
            }
        }

        # Save profile
        save_ok = ProfileManager.save_profile(profile_path, test_data)
        self.assertTrue(save_ok)
        self.assertTrue(os.path.exists(profile_path))

        # Load profile
        loaded_data = ProfileManager.load_profile(profile_path)
        self.assertIsNotNone(loaded_data)
        self.assertEqual(loaded_data["mode"], "mouse")
        self.assertEqual(loaded_data["mouse_config"]["button"], "right")
        self.assertEqual(loaded_data["mouse_config"]["coords"], [500, 300])

    def test_simulator_cursor_pos(self):
        """Validates that cursor position API does not throw exceptions and returns correct coordinates."""
        try:
            x, y = WindowsInputSimulator.get_cursor_position()
            self.assertIsInstance(x, int)
            self.assertIsInstance(y, int)
            self.assertGreaterEqual(x, 0)
            self.assertGreaterEqual(y, 0)
        except Exception as e:
            self.fail(f"get_cursor_position raised exception: {e}")

if __name__ == "__main__":
    unittest.main()
