# Save and load the app data (fridge, passport, history) as a JSON file.

import json
import os

from fridgequest.models import Fridge, Ingredient

# Default place where the data is saved
DATA_FILE = "data/fridgequest.json"


def empty_data():
    # Starting data for a new user
    return {"fridge": [], "passport": [], "history": []}


def load_data(path=DATA_FILE):
    # First start: there is no file yet, so we start empty
    if not os.path.exists(path):
        return empty_data()

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_data(data, path=DATA_FILE):
    # Create the folder if it does not exist yet (e.g. after cloning from GitHub)
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)

    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


def fridge_from_data(data):
    # Turn the saved dictionaries back into a Fridge with Ingredient objects
    fridge = Fridge()
    for item in data["fridge"]:
        fridge.add(Ingredient(item["name"], item["status"]))
    return fridge