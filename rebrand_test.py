"""Offline upgrade checks: keep existing settings and audio during the rebrand."""
import os
import runpy
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import app_paths
import startup
from settings import load_settings, save_settings


class UpgradeTests(unittest.TestCase):
    def test_storage_and_packaged_preferences(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            current, legacy = root / "SCEWS", root / "SCSAM"
            executable = root / "portable" / "SCEWS.exe"
            executable.parent.mkdir()
            with patch.dict(os.environ, LOCALAPPDATA=str(root)):
                self.assertEqual(app_paths.user_data_dir(), current)
                legacy.mkdir()
                prefs, error = load_settings(legacy / "settings.json")
                self.assertFalse(error)
                prefs["voice_pack"] = "Deutsch"
                prefs["volumes"]["master"] = 0.42
                prefs["warnings"]["ALTITUDE"] = True
                prefs["warning_bindings"]["ALTITUDE"]["keybind"] = dict(
                    scan_code=65, keypad=False, label="f7")
                save_settings(prefs, legacy / "settings.json")
                clip = legacy / "CustomSounds" / "Voice_MISSILE.clip"
                clip.parent.mkdir()
                clip.write_bytes(b"existing override")
                voice = legacy / "VoicePacks" / "Deutsch" / "PullUp.wav"
                voice.parent.mkdir(parents=True)
                voice.write_bytes(b"existing voice")
                self.assertEqual(app_paths.user_data_dir(), legacy)
                with patch.object(sys, "frozen", True, create=True), patch.object(
                        sys, "executable", str(executable)):
                    config = runpy.run_path(str(Path(__file__).with_name("settings.py")))
                    path = config["SETTINGS_PATH"]
                    self.assertEqual(path, legacy / "settings.json")
                    self.assertEqual(config["load_settings"](), (prefs, ""))
                    self.assertEqual((path.parent / clip.relative_to(legacy)).read_bytes(),
                                     b"existing override")
                    self.assertTrue((path.parent / voice.relative_to(legacy)).is_file())
                    portable = executable.with_name("settings.json")
                    save_settings(prefs, portable)
                    config = runpy.run_path(str(Path(__file__).with_name("settings.py")))
                    self.assertEqual(config["SETTINGS_PATH"], portable)
                    self.assertEqual(config["load_settings"](), (prefs, ""))
                current.mkdir()
                self.assertEqual(app_paths.user_data_dir(), current)
                self.assertEqual(load_settings(legacy / "settings.json"), (prefs, ""))

    def test_existing_agreement_is_remembered(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            legacy = root / "SCSAM"
            legacy.mkdir()
            marker = legacy / "agreement_version.txt"
            marker.write_text(startup.AGREEMENT_VERSION, encoding="utf-8")
            with patch.dict(os.environ, LOCALAPPDATA=str(root)):
                app_dir = app_paths.user_data_dir()
                with patch.object(startup, "APP_DIR", app_dir), patch.object(
                        startup, "ACCEPTANCE_FILE", app_dir / marker.name):
                    self.assertTrue(startup.agreement_remembered())


if __name__ == "__main__":
    unittest.main()
