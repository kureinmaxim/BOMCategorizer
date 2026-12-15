"""The application package must retain its Python module layout in the DMG."""

from pathlib import Path
import tempfile
import unittest

from deployment.macos_bundle import package_data_files


class MacOSBundleLayoutTest(unittest.TestCase):
    def test_modern_import_paths_and_help(self):
        files = dict(package_data_files(Path("bom_categorizer"), "modern"))
        self.assertIn("bom_categorizer/__init__.py", files["bom_categorizer"])
        self.assertNotIn("bom_categorizer/gui.py", files["bom_categorizer"])
        self.assertIn("bom_categorizer/DRAG_DROP_README.md", files["bom_categorizer"])
        self.assertIn("bom_categorizer/tru_rkm_processor.py", files["bom_categorizer"])
        self.assertIn("bom_categorizer/gui/__init__.py", files["bom_categorizer/gui"])
        self.assertIn("bom_categorizer/gui/main_window.py", files["bom_categorizer/gui"])
        self.assertIn("bom_categorizer/shared/config.py", files["bom_categorizer/shared"])

    def test_standard_keeps_legacy_gui(self):
        files = dict(package_data_files(Path("bom_categorizer"), "standard"))
        self.assertIn("bom_categorizer/gui.py", files["bom_categorizer"])
        self.assertNotIn("bom_categorizer/gui", files)

    def test_exclude_local_configuration_and_bytecode(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "bom_categorizer"
            (root / "__pycache__").mkdir(parents=True)
            for relative in ("__init__.py", "config.json", "__pycache__/x.pyc"):
                (root / relative).touch()
            self.assertEqual(
                dict(package_data_files(root, "modern")),
                {"bom_categorizer": [(root / "__init__.py").as_posix()]},
            )
