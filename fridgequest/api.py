# Functions that get recipe data from TheMealDB
# This is the only file in the project that talks to the internet

import requests

BASE_URL = "https://www.themealdb.com/api/json/v1/1"

def fetch_meals(endpoint, params):
    # Ask the API and always return a list (empty if nothing was found)
    response = requests.get(f"{BASE_URL}/{endpoint}", params=params, timeout=10)
    meals = response.json()["meals"]

    if meals is None:
        return []
    return meals


def extract_ingredients(meal):
    # The API stores ingredients in 20 separate fields (strIngredient1 to 20)
    ingredients = []
    for number in range(1, 21):
        value = meal.get(f"strIngredient{number}")

        # Skip empty fields ("" or None)
        if value and value.strip():
            ingredients.append(value.strip().lower())

    return ingredients

def simplify_meal(meal):
    # Keep only what the app needs, with simple key names
    return {
        "id": meal["idMeal"],
        "name": meal["strMeal"],
        "area": meal["strArea"],
        "image": meal["strMealThumb"],
        "instructions": meal["strInstructions"],
        "ingredients": extract_ingredients(meal),
    }


def search_by_ingredient(ingredient):
    # The API uses underscores instead of spaces, e.g. "chicken_breast"
    name = ingredient.replace(" ", "_")
    meals = fetch_meals("filter.php", {"i": name})

    # We only need the IDs, details come later
    return [meal["idMeal"] for meal in meals]


def search_by_area(area):
    # All recipes from one country, e.g. "Italian"
    meals = fetch_meals("filter.php", {"a": area})
    return [meal["idMeal"] for meal in meals]


def get_meal_details(meal_id):
    # Full recipe for one ID, or None if it does not exist
    meals = fetch_meals("lookup.php", {"i": meal_id})

    if not meals:
        return None
    return simplify_meal(meals[0])

def get_areas():
    # Countries / cuisines for the passport.
    # Only countries that really have recipes, otherwise the passport could never be completed.
    areas = fetch_meals("list.php", {"a": "list"})

    names = []
    for area in areas:
        name = area["strArea"]
        if name != "Unknown" and search_by_area(name):
            names.append(name)

    return names

def get_ingredient_names():
    # Official ingredient names, used for the selector in the app
    ingredients = fetch_meals("list.php", {"i": "list"})
    names = [ingredient["strIngredient"].lower() for ingredient in ingredients]
    return sorted(names)

def get_recipes_by_ids(ids, limit=8):
    # Full details for the first recipes in a list of IDs
    recipes = []
    for meal_id in ids[:limit]:
        meal = get_meal_details(meal_id)
        if meal is not None:
            recipes.append(meal)
    return recipes


def get_recipes_with_ingredient(ingredient, limit=8):
    # Recipes that use one ingredient (for Rescue mode)
    return get_recipes_by_ids(search_by_ingredient(ingredient), limit)


def get_recipes_from_area(area, limit=8):
    # Recipes from one country (for Explore mode)
    return get_recipes_by_ids(search_by_area(area), limit)