"""
TheMealDB API client for FridgeQuest.

Every public function in this module makes one HTTP request and returns
clean Python data structures.  No user interaction or file I/O happens
here — that keeps the module easy to test with mocked responses.

API docs: https://www.themealdb.com/api.php
"""

import re
import socket
import string

import requests
import urllib3.util.connection

BASE_URL = "https://www.themealdb.com/api/json/v1/1"

_original_gai_family = urllib3.util.connection.allowed_gai_family


def _get(url, **kwargs):
    """requests.get wrapper that forces IPv4 to avoid IPv6 timeouts."""
    old = urllib3.util.connection.allowed_gai_family
    urllib3.util.connection.allowed_gai_family = lambda: socket.AF_INET
    try:
        return requests.get(url, **kwargs)
    finally:
        urllib3.util.connection.allowed_gai_family = old


# ── Helper functions for cleaning raw API data ──────────────────────────


def extract_ingredients(meal: dict) -> list[str]:
    """Pull non-empty ingredient names from a raw MealDB meal dict."""
    ingredients: list[str] = []
    for i in range(1, 21):
        value = (meal.get(f"strIngredient{i}") or "").strip()
        if value:
            ingredients.append(value.lower())
    return ingredients


def extract_measures(meal: dict) -> dict[str, str]:
    """Return how much of each ingredient the recipe needs.

    Example: {"rice": "1 cup", "milk": "4 cups"}
    The API stores them in pairs: strIngredient1 + strMeasure1, and so on.
    """
    measures: dict[str, str] = {}
    for i in range(1, 21):
        name = (meal.get(f"strIngredient{i}") or "").strip().lower()
        amount = (meal.get(f"strMeasure{i}") or "").strip()
        if name:
            measures[name] = amount
    return measures


def split_steps(instructions: str) -> list[str]:
    """Split the long instruction text into separate steps.

    The text uses line breaks between steps.  Some recipes also have
    lines that only say "1", "2" or "STEP 3"; we skip those, because we
    number the steps ourselves.
    """
    steps: list[str] = []
    for line in (instructions or "").splitlines():
        line = line.strip()
        if not line:
            continue
        # Skip lines like "1", "2.", "Step 3" or "STEP 4:"
        if re.fullmatch(r"(step\s*)?\d+[.:)]?", line, flags=re.IGNORECASE):
            continue
        # Remove a number at the start, e.g. "1. Boil water" -> "Boil water"
        line = re.sub(r"^(step\s*)?\d+[.:)]\s*", "", line, flags=re.IGNORECASE)
        steps.append(line)
    return steps


def simplify_meal(meal: dict) -> dict:
    """Convert a raw MealDB meal dict into the simplified format used internally."""
    return {
        "id": meal["idMeal"],
        "name": meal["strMeal"],
        # TheMealDB always fills "strCountry" (e.g. "Italy"), while "strArea"
        # is often empty (None).  So we use the country first.
        "area": meal.get("strCountry") or meal.get("strArea") or "Unknown",
        "ingredients": extract_ingredients(meal),
        "measures": extract_measures(meal),
        "instructions": meal.get("strInstructions", ""),
        "steps": split_steps(meal.get("strInstructions", "")),
        "thumb": meal.get("strMealThumb", ""),
    }


# ── Public API functions ────────────────────────────────────────────────


def list_ingredients():
    """Return all ingredient names known to TheMealDB, sorted and lowercase.

    The Streamlit app uses this list in a selectbox so users pick real
    ingredient names that actually match recipes in the database.
    """
    resp = _get(
        f"{BASE_URL}/list.php",
        params={"i": "list"},
        timeout=10,
    )
    resp.raise_for_status()

    meals = resp.json().get("meals") or []
    return sorted([m["strIngredient"].lower() for m in meals if m.get("strIngredient")])


def search_by_ingredient(ingredient: str) -> list[dict]:
    """Find recipes that contain *ingredient*.

    Returns a list of lightweight dicts::

        [{"id": "52772", "name": "Teriyaki Chicken", "thumb": "https://…"}, …]

    An empty list means the API found nothing (not an error).
    """
    resp = _get(
        f"{BASE_URL}/filter.php",
        params={"i": ingredient},
        timeout=10,
    )
    resp.raise_for_status()

    meals = resp.json().get("meals") or []
    return [
        {"id": m["idMeal"], "name": m["strMeal"], "thumb": m["strMealThumb"]}
        for m in meals
    ]


def get_recipe_details(meal_id: str) -> dict | None:
    """Fetch full details for a single recipe by its MealDB *meal_id*.

    Returns a dict with the keys ``id``, ``name``, ``area``,
    ``ingredients`` (list[str]), ``instructions``, and ``thumb``.
    Returns None if the id doesn't match anything.
    """
    resp = _get(
        f"{BASE_URL}/lookup.php",
        params={"i": meal_id},
        timeout=10,
    )
    resp.raise_for_status()

    meals = resp.json().get("meals")
    if not meals:
        return None
    return simplify_meal(meals[0])


def list_areas() -> list[str]:
    """Return every cuisine area known to TheMealDB.

    Example result: ``["American", "British", "Chinese", …]``
    """
    resp = _get(
        f"{BASE_URL}/list.php",
        params={"a": "list"},
        timeout=10,
    )
    resp.raise_for_status()

    meals = resp.json().get("meals") or []
    return [m["strArea"] for m in meals if m["strArea"] != "Unknown"]


def search_by_area(area: str) -> list[dict]:
    """Find recipes from a specific cuisine *area* (e.g. "Japanese").

    Returns the same lightweight format as :func:`search_by_ingredient`.
    """
    resp = _get(
        f"{BASE_URL}/filter.php",
        params={"a": area},
        timeout=10,
    )
    resp.raise_for_status()

    meals = resp.json().get("meals") or []
    return [
        {"id": m["idMeal"], "name": m["strMeal"], "thumb": m["strMealThumb"]}
        for m in meals
    ]


def get_all_recipes() -> list[dict]:
    """Download every recipe of TheMealDB (about 800) with full details.

    The API can search recipes by their first letter, so we simply ask
    for "a", "b", "c", ... "z" (26 requests) and put all results together.
    The app caches the result, so this only happens once.
    """
    recipes: list[dict] = []
    for letter in string.ascii_lowercase:
        resp = _get(f"{BASE_URL}/search.php", params={"f": letter}, timeout=10)
        resp.raise_for_status()
        meals = resp.json().get("meals") or []
        for meal in meals:
            recipes.append(simplify_meal(meal))
    return recipes
