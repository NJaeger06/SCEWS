"""Per-user storage shared by startup, preferences and diagnostic logs."""
import os
from pathlib import Path


def user_data_dir():
    """Reuse an existing installation without moving settings or custom audio."""
    root = Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
    current = root / "SCEWS"
    legacy = root / "SCSAM"
    if not current.exists() and legacy.is_dir():
        return legacy
    return current
