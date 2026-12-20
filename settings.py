"""Persistent control panel preferences."""
import json
import os
import math
import sys
from pathlib import Path

WARNINGS = {
    "SH_LOW": "Shields low", "SH_CRIT": "Shields critical", "SH_DOWN": "Shields down",
    "MISSILE": "Incoming missile", "LOCK": "Radar lock",
    "PULL": "Pull up", "RED": "Collision", "SINK": "Sink rate",
    "YELLOW": "Proximity", "ALTITUDE": "Altitude callouts",
    "FUEL": "Low fuel", "FLARES": "Flares", "NOISE": "Noise decoys",
}
VOLUMES = {"master": 0.60, "voice": 0.30, "warning": 0.30, "radar": 0.30}
SETTINGS_PATH = Path(sys.executable if getattr(sys, "frozen", False) else __file__).with_name("settings.json")
# Respect portable installations. New installs share preferences across upgrades.
if getattr(sys, "frozen", False) and not SETTINGS_PATH.is_file():
    SETTINGS_PATH = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "SCSAM" / "settings.json"
DEFAULT_BINDING = {"scan_code": 9, "keypad": False, "label": "8"}


def mixer_levels(settings):
    levels = settings["volumes"].copy()
    for key, enabled in settings["channels"].items():
        if not enabled:
            levels[key] = 0.0
    return levels


def load_settings(path=SETTINGS_PATH):
    settings = {
        "enabled": True, "auto_telemetry": False, "keybind": DEFAULT_BINDING.copy(),
        "voice_pack": "Vesper",
        "controller": None, "channels": dict(voice=True, warning=True, radar=True),
        "warnings": {key: key not in {"SINK", "ALTITUDE", "FUEL"} for key in WARNINGS}, "volumes": VOLUMES.copy(),
    }
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return settings, ""
    except (ValueError, OSError) as error:
        return settings, f"Could not load settings: {error}"
    if not isinstance(saved, dict):
        return settings, "Settings must contain a JSON object."
    if type(saved.get("enabled")) is bool:
        settings["enabled"] = saved["enabled"]
    if type(saved.get("auto_telemetry")) is bool:
        settings["auto_telemetry"] = saved["auto_telemetry"]
    pack = saved.get("voice_pack")
    if isinstance(pack, str) and pack.strip() and all(c.isprintable() for c in pack):
        settings["voice_pack"] = pack
    binding = saved.get("keybind")
    if (isinstance(binding, dict)
            and type(binding.get("scan_code")) is int
            and binding["scan_code"] != 0
            and type(binding.get("keypad")) is bool
            and isinstance(binding.get("label"), str) and binding["label"].strip()):
        settings["keybind"] = binding
    controller = saved.get("controller")
    if (isinstance(controller, dict)
            and isinstance(controller.get("guid"), str) and controller["guid"]
            and isinstance(controller.get("name"), str) and controller["name"]
            and type(controller.get("slot")) is int and controller["slot"] >= 0
            and type(controller.get("button")) is int and controller["button"] >= 0):
        settings["controller"] = controller
    channels = saved.get("channels")
    if isinstance(channels, dict):
        for key in settings["channels"]:
            if type(channels.get(key)) is bool:
                settings["channels"][key] = channels[key]
    warnings = saved.get("warnings")
    if isinstance(warnings, dict):
        for key in WARNINGS:
            if type(warnings.get(key)) is bool:
                settings["warnings"][key] = warnings[key]
    volumes = saved.get("volumes")
    if isinstance(volumes, dict):
        for key in VOLUMES:
            value = volumes.get(key)
            if type(value) in (float, int) and 0 <= value <= 1 and math.isfinite(value):
                settings["volumes"][key] = float(value)
    return settings, ""


def save_settings(settings, path=SETTINGS_PATH):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)
