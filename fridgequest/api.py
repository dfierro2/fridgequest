"""
Functions that load recipes from TheMealDB.
API documentation: https://www.themealdb.com/api.php
"""

import socket
from urllib.parse import quote

import requests
import urllib3.util.connection

BASE_URL = "https://www.themealdb.com/api/json/v1/1"
IMAGE_URL = "https://www.themealdb.com/images/ingredients"


# The API was very slow for us over IPv6, so we tell requests to use IPv4 only.
def use_ipv4():
    """Tells requests to use IPv4."""
    return socket.AF_INET


urllib3.util.connection.allowed_gai_family = use_ipv4


def get_json(path, params):
    """Asks TheMealDB for data and returns the answer as a dictionary."""
    response = requests.get(BASE_URL + path, params=params, timeout=10)
    response.raise_for_status()  # stops with an error if the request failed
    return response.json()


def extract_ingredients(meal):
    """Collects the ingredient names of a recipe, e.g. ["rice", "milk"].

    The API has 20 fields strIngredient1 ... strIngredient20, many are empty.
    """
    ingredients = []
    for i in range(1, 21):
        name = meal.get(f"strIngredient{i}") or ""
        if name.strip() != "":
            ingredients.append(name.strip().lower())
    return ingredients


def extract_measures(meal):
    """Collects the amount of every ingredient, e.g. {"rice": "1 cup"}.

    strMeasure1 belongs to strIngredient1, strMeasure2 to strIngredient2, ...
    """
    measures = {}
    for i in range(1, 21):
        name = meal.get(f"strIngredient{i}") or ""
        amount = meal.get(f"strMeasure{i}") or ""
        if name.strip() != "":
            measures[name.strip().lower()] = amount.strip()
    return measures


def split_steps(text):
    """Splits the instructions into a list of steps, one step per line."""
    steps = []
    if not text:
        return steps

    for line in text.splitlines():
        line = line.strip()
        if line == "":
            continue

        # Some recipes have lines that only say "1" or "STEP 2".
        # We number the steps ourselves, so we skip those lines.
        number = line.lower().replace("step", "").strip(" .:)")
        if number.isdigit():
            continue

        # "1. Boil water" becomes "Boil water"
        words = line.split(" ", 1)
        if len(words) == 2 and words[0].strip(".:)").isdigit():
            line = words[1]

        steps.append(line)
    return steps


def simplify_meal(meal):
    """Keeps only the information we need from a recipe of the API."""
    # "strCountry" is always filled (e.g. "Italy"), "strArea" is often empty
    area = meal.get("strCountry") or meal.get("strArea") or "Unknown"
    return {
        "id": meal["idMeal"],
        "name": meal["strMeal"],
        "area": area,
        "ingredients": extract_ingredients(meal),
        "measures": extract_measures(meal),
        "instructions": meal.get("strInstructions", ""),
        "steps": split_steps(meal.get("strInstructions", "")),
        "thumb": meal.get("strMealThumb", ""),
    }


def list_ingredients():
    """Gets all ingredient names that TheMealDB knows, sorted A-Z."""
    data = get_json("/list.php", {"i": "list"})
    meals = data.get("meals") or []
    return sorted([m["strIngredient"].lower() for m in meals if m["strIngredient"]])


def get_all_recipes():
    """Downloads all recipes (about 800).

    The API can search recipes by their first letter, so we ask for
    every letter from a to z and put all the results in one list.
    """
    recipes = []
    for letter in "abcdefghijklmnopqrstuvwxyz":
        data = get_json("/search.php", {"f": letter})
        meals = data.get("meals") or []
        for meal in meals:
            recipes.append(simplify_meal(meal))
    return recipes


def ingredient_image_url(name):
    """Builds the link to the small picture of an ingredient.

    A link can't have spaces. quote() turns them into %20, so it also
    works for "olive oil".
    """
    return f"{IMAGE_URL}/{quote(name)}-small.png"


def ingredient_has_picture(name):
    """Checks if TheMealDB has a picture for this ingredient.

    requests.head() only asks for the status, without downloading the
    picture. 200 means it exists, 404 means there is no picture.
    """
    try:
        response = requests.head(ingredient_image_url(name), timeout=5)
        return response.status_code == 200
    except requests.RequestException:
        return False
