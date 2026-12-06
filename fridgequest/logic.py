"""
Pure game logic for FridgeQuest.

This module contains **no I/O** — no ``input()``, no ``requests``, no file
access.  It receives data, transforms it, and returns results.  That makes
every function trivially unit-testable.
"""

import random

# Things everybody has at home.  Nobody adds "warm water" to their fridge,
# so these never count as missing and never go on the shopping list.
BASIC_INGREDIENTS = {
    "water", "warm water", "cold water", "hot water", "boiling water", "ice cubes",
    "salt", "sea salt", "kosher salt", "coarse salt",
    "pepper", "black pepper", "ground black pepper",
}


# ── Rescue logic ─────────────────────────────────────────────────────────

def compute_rescue(
    recipe_ingredients: set[str],
    fridge_names: set[str],
    urgent_or_soon: set[str],
) -> tuple[set[str], set[str], set[str]]:
    """Compare a recipe's ingredients against the fridge using set operations.

    Args:
        recipe_ingredients: all ingredient names the recipe requires.
        fridge_names:       every ingredient currently in the fridge.
        urgent_or_soon:     the subset of fridge items marked urgent or soon.

    Returns:
        A 3-tuple of sets ``(rescued, available, missing)``:

        * **rescued** — in the fridge *and* urgent/soon → saved from waste.
        * **available** — in the fridge but still fresh → handy, not critical.
        * **missing** — not in the fridge and not a basic ingredient
          (water, salt, pepper, ...) → the shopping list.
    """
    rescued = recipe_ingredients & urgent_or_soon
    available = (recipe_ingredients & fridge_names) - rescued
    missing = recipe_ingredients - fridge_names - BASIC_INGREDIENTS
    return rescued, available, missing


def rank_recipes(
    recipes_with_details: list[dict],
    fridge,
) -> list[tuple[dict, set, set, set]]:
    """Score and sort recipes by how many ingredients they rescue.

    Args:
        recipes_with_details: recipe dicts from ``api.get_recipe_details``.
        fridge: a :class:`~fridgequest.models.Fridge` instance.

    Returns:
        A list of ``(recipe, rescued, available, missing)`` tuples sorted
        by *most rescued first*, then *fewest missing* as a tie-breaker.
    """
    fridge_names = fridge.get_names()
    urgent_or_soon = {i.name for i in fridge.get_by_status("urgent", "soon")}

    scored: list[tuple[dict, set, set, set]] = []
    for recipe in recipes_with_details:
        recipe_set = set(recipe["ingredients"])
        rescued, available, missing = compute_rescue(
            recipe_set, fridge_names, urgent_or_soon
        )
        scored.append((recipe, rescued, available, missing))

    # Primary sort: most rescued (descending).  Secondary: fewest missing.
    scored.sort(key=lambda entry: (-len(entry[1]), len(entry[3])))
    return scored


def rescue_suggestions(all_recipes: list[dict], fridge) -> list[tuple[dict, set, set, set]]:
    """Return every recipe that uses at least one ingredient from the fridge.

    The list is ranked with :func:`rank_recipes`, so recipes that save the
    most "urgent"/"soon" ingredients come first.
    """
    ranked = rank_recipes(all_recipes, fridge)
    # entry = (recipe, rescued, available, missing)
    return [entry for entry in ranked if entry[1] or entry[2]]


# ── Passport ─────────────────────────────────────────────────────────────

def stamp_passport(passport: list[str], area: str) -> bool:
    """Add *area* to the passport if it hasn't been stamped yet.

    Returns True when the stamp is new, False when it already existed.
    """
    if area not in passport:
        passport.append(area)
        return True
    return False


def countries_with_recipes(recipes: list[dict]) -> list[str]:
    """Return every country that has at least one recipe, sorted A–Z.

    A set removes duplicates, sorted() turns it back into a list.
    """
    return sorted({r["area"] for r in recipes if r["area"] != "Unknown"})


def recipes_from_country(recipes: list[dict], country: str) -> list[dict]:
    """Return only the recipes from *country*."""
    return [r for r in recipes if r["area"] == country]


def pick_next_destination(
    all_areas: list[str],
    passport: list[str],
) -> str | None:
    """Choose a random cuisine area that isn't in the passport yet.

    Returns None when every area has already been visited — the player
    completed the world tour!
    """
    unvisited = [a for a in all_areas if a not in passport]
    if not unvisited:
        return None
    return random.choice(unvisited)


def favorite_country(history: list[dict]) -> str | None:
    """Return the country you cooked from most often.

    If several countries are tied, the one you cooked most recently wins.
    """
    counts: dict[str, int] = {}
    for entry in history:
        area = entry.get("area")
        if area:
            counts[area] = counts.get(area, 0) + 1

    favorite = None
    # Go through the history in order; ">=" lets a later country win a tie
    for entry in history:
        area = entry.get("area")
        if area and (favorite is None or counts[area] >= counts[favorite]):
            favorite = area
    return favorite


# ── Statistics ───────────────────────────────────────────────────────────

def compute_statistics(
    history: list[dict],
    passport: list[str],
    fridge,
) -> dict:
    """Build a summary dict from the player's accumulated game data.

    Args:
        history:  list of cooking-history entries.
        passport: list of visited cuisine-area strings.
        fridge:   a :class:`~fridgequest.models.Fridge` instance.

    Returns:
        A dict with the following keys:
        ``recipes_cooked``, ``ingredients_rescued``,
        ``countries_visited``, ``passport``, ``fridge_size``,
        ``urgent_count``, ``top_rescued``.
    """
    recipes_cooked = len(history)

    # Flatten every rescued ingredient from every cooking session.
    all_rescued: list[str] = []
    for entry in history:
        all_rescued.extend(entry.get("rescued", []))
    ingredients_rescued = len(all_rescued)

    # Find the single ingredient rescued most often (frequency count).
    top_rescued: str | None = None
    if all_rescued:
        freq: dict[str, int] = {}
        for name in all_rescued:
            freq[name] = freq.get(name, 0) + 1
        top_rescued = max(freq, key=freq.get)    # type: ignore[arg-type]

    return {
        "recipes_cooked": recipes_cooked,
        "ingredients_rescued": ingredients_rescued,
        "countries_visited": len(passport),
        "passport": list(passport),
        "fridge_size": len(fridge),
        "urgent_count": len(fridge.get_by_status("urgent")),
        "top_rescued": top_rescued,
    }
