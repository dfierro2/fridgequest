"""
Load and save all game data in one JSON file (data/fridgequest.json).
"""

import json
import os

# The data folder is next to the fridgequest folder
PROJECT_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DATA_PATH = os.path.join(PROJECT_FOLDER, "data", "fridgequest.json")


def load_data(path=DEFAULT_DATA_PATH):
    """Loads the saved data. If there is no file yet, it starts with empty data."""
    if not os.path.exists(path):
        return {"fridge": [], "pantry": [], "passport": [], "history": []}

    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)

    # Older files were saved before the pantry existed
    if "pantry" not in data:
        data["pantry"] = []
    return data


def save_data(data, path=DEFAULT_DATA_PATH):
    """Saves the data as JSON. Creates the folder if it does not exist."""
    os.makedirs(os.path.dirname(path), exist_ok=True)

    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)
