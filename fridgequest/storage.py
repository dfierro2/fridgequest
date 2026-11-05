"""
Persistence layer for FridgeQuest.

All game state lives in a single JSON file.  This module handles
loading, saving, and providing sensible defaults when no file exists yet.
"""

import json
from pathlib import Path

# Default path: <project_root>/data/fridgequest.json
DEFAULT_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "fridgequest.json"

# Template for a brand-new save — every key the game expects is present.
EMPTY_DATA: dict = {
    "fridge": [],
    "passport": [],
    "history": [],
}


def load_data(path: Path | str | None = None) -> dict:
    """Load game state from *path* (or the default location).

    Returns EMPTY_DATA when the file doesn't exist yet, so callers
    never need to handle the first-run case themselves.
    """
    path = Path(path) if path else DEFAULT_DATA_PATH

    if not path.exists():
        return dict(EMPTY_DATA)          # fresh copy, not a reference

    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def save_data(data: dict, path: Path | str | None = None) -> None:
    """Write game state to *path* (or the default location).

    Parent directories are created automatically so the very first save
    works even if the ``data/`` folder hasn't been created manually.
    """
    path = Path(path) if path else DEFAULT_DATA_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=4, ensure_ascii=False)
