"""
The logic of FridgeQuest: which recipes rescue food, the passport and
the statistics. No input(), no internet and no files here, so every
function is easy to test.
"""

import random

# Things everybody has at home. Nobody adds "warm water" to their fridge,
# so these never count as missing and never go on the shopping list.
BASIC_INGREDIENTS = {
    "water", "warm water", "cold water", "hot water", "boiling water", "ice cubes",
    "salt", "sea salt", "kosher salt", "coarse salt",
    "pepper", "black pepper", "ground black pepper",
}


# Rescue

def compute_rescue(recipe_ingredients, fridge_names, urgent_or_soon, pantry=None):
    """Compares the ingredients of a recipe with the fridge (using sets).

    The pantry has the things you keep outside the fridge, like sugar
    or flour. They are never missing, just like salt and water.

    Returns three sets:
    - rescued:   in the fridge and "urgent" or "soon" (saved from the bin)
    - available: in the fridge and still fresh
    - missing:   not in the fridge and not in the pantry (shopping list)
    """
    if pantry is None:
        pantry = set()
    rescued = recipe_ingredients & urgent_or_soon
    available = (recipe_ingredients & fridge_names) - rescued
    missing = recipe_ingredients - fridge_names - BASIC_INGREDIENTS - pantry
    return rescued, available, missing


def sort_key(result):
    """Decides the order: many rescued first, then few missing.
    The minus puts the biggest number first.
    """
    recipe, rescued, available, missing = result
    return (-len(rescued), len(missing))


def rank_recipes(recipes, fridge, pantry=None):
    """Sorts the recipes: most rescued ingredients first, then fewest missing.

    Returns a list of (recipe, rescued, available, missing).
    """
    fridge_names = fridge.get_names()
    urgent_or_soon = {i.name for i in fridge.get_by_status("urgent", "soon")}

    results = []
    for recipe in recipes:
        rescued, available, missing = compute_rescue(
            set(recipe["ingredients"]), fridge_names, urgent_or_soon, pantry
        )
        results.append((recipe, rescued, available, missing))

    results.sort(key=sort_key)
    return results


def rescue_suggestions(recipes, fridge, pantry=None):
    """Keeps only the recipes that use something from the fridge."""
    suggestions = []
    for recipe, rescued, available, missing in rank_recipes(recipes, fridge, pantry):
        if rescued or available:
            suggestions.append((recipe, rescued, available, missing))
    return suggestions


def take_turns(suggestions):
    """Mixes the suggestions, so the next recipe rescues something else.

    Without this, "Show another" often shows five recipes in a row for
    the same ingredient. We put the recipes in groups (one group per
    rescued ingredient) and then take one recipe from each group in turn.
    Recipes that rescue nothing stay at the end.
    """
    groups = {}
    rest = []
    for result in suggestions:
        rescued = result[1]
        if not rescued:
            rest.append(result)
            continue
        key = ", ".join(sorted(rescued))
        if key not in groups:
            groups[key] = []
        groups[key].append(result)

    mixed = []
    while len(mixed) < len(suggestions) - len(rest):
        for key in groups:
            if groups[key]:
                mixed.append(groups[key].pop(0))
    return mixed + rest


# Countries and passport

def countries_with_recipes(recipes):
    """Gets every country that has at least one recipe, sorted A-Z."""
    countries = {r["area"] for r in recipes if r["area"] != "Unknown"}
    return sorted(countries)


def recipes_from_country(recipes, country):
    """Gets only the recipes from one country."""
    return [r for r in recipes if r["area"] == country]


def stamp_passport(passport, area):
    """Adds a country to the passport.
    Returns True if it is a new stamp.
    """
    if area in passport:
        return False
    passport.append(area)
    return True


def pick_next_destination(countries, passport):
    """Picks a random country that is not in the passport yet.
    Returns None if there is no new country left.
    """
    not_visited = [c for c in countries if c not in passport]
    if not not_visited:
        return None
    return random.choice(not_visited)


# Statistics

def count_items(items):
    """Counts how often every item appears, e.g. ["a", "b", "a"] -> {"a": 2, "b": 1}."""
    counts = {}
    for item in items:
        counts[item] = counts.get(item, 0) + 1
    return counts


def favorite_country(history):
    """Finds the country you cooked from most often.

    If two countries are tied, the one you cooked most recently wins.
    """
    countries = [entry["area"] for entry in history if entry.get("area")]
    if not countries:
        return None

    counts = count_items(countries)
    favorite = countries[0]
    for country in countries:
        # ">=" means a later country wins a tie
        if counts[country] >= counts[favorite]:
            favorite = country
    return favorite


def compute_statistics(history, passport, fridge):
    """Collects all numbers for the statistics in one dictionary."""
    all_rescued = []
    for entry in history:
        all_rescued.extend(entry.get("rescued", []))

    top_rescued = None
    if all_rescued:
        counts = count_items(all_rescued)
        top_rescued = max(counts, key=counts.get)

    return {
        "recipes_cooked": len(history),
        "ingredients_rescued": len(all_rescued),
        "countries_visited": len(passport),
        "passport": list(passport),
        "fridge_size": len(fridge),
        "urgent_count": len(fridge.get_by_status("urgent")),
        "top_rescued": top_rescued,
    }
