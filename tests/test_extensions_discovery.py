from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.utils import extensions as extensions_module
from src.utils.extensions import is_discoverable_extension, walk_extensions

EXPECTED_EXTENSIONS = [
    "src.commands.admin.extensions",
    "src.commands.general",
    "src.commands.mole_talk",
    "src.events.event",
]


class TestWalkExtensions(unittest.TestCase):
    def test_walk_extensions_finds_all_four(self):
        self.assertEqual(walk_extensions(), EXPECTED_EXTENSIONS)

    def test_walk_extensions_returns_sorted_list(self):
        found = walk_extensions()
        self.assertEqual(found, sorted(found))
        self.assertIsInstance(found, list)

    def test_walk_extensions_returns_new_list_each_call(self):
        first = walk_extensions()
        first.append("src.injected")
        self.assertEqual(walk_extensions(), EXPECTED_EXTENSIONS)

    def test_walk_extensions_is_cached(self):
        extensions_module._discover_cached.cache_clear()
        walk_extensions()
        info_before = extensions_module._discover_cached.cache_info()
        walk_extensions()
        info_after = extensions_module._discover_cached.cache_info()
        self.assertGreater(info_after.hits, info_before.hits)

    def test_is_discoverable_extension_true_for_known(self):
        for name in EXPECTED_EXTENSIONS:
            self.assertTrue(is_discoverable_extension(name))

    def test_is_discoverable_extension_false_for_unknown(self):
        self.assertFalse(is_discoverable_extension("src.commands.nope"))
        self.assertFalse(is_discoverable_extension("os.system"))
        self.assertFalse(is_discoverable_extension("src.events.event.extra"))

    def test_is_discoverable_extension_false_for_deleted_old_path(self):
        self.assertFalse(is_discoverable_extension("src.commands.extensions"))

    def test_is_discoverable_extension_false_for_path_traversal(self):
        self.assertFalse(is_discoverable_extension("../../../etc/passwd"))
        self.assertFalse(is_discoverable_extension("src.commands.general; rm -rf /"))

    def test_file_with_syntax_error_is_still_listed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "broken.py"
            path.write_text("def setup(bot)\n    pass\n", encoding="utf-8")
            self.assertTrue(extensions_module._defines_setup(str(path)))

    def test_file_without_setup_is_not_listed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "helper.py"
            path.write_text("VALUE = 1\n", encoding="utf-8")
            self.assertFalse(extensions_module._defines_setup(str(path)))

    def test_walk_extensions_skips_private_modules(self):
        for name in walk_extensions():
            self.assertFalse(any(part.startswith("_") for part in name.split(".")))


if __name__ == "__main__":
    unittest.main()
