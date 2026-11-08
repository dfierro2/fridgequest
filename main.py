#!/usr/bin/env python3
"""
🧊 FRIDGEQUEST — Rescue food, explore cuisines, collect passport stamps!

This is the main entry-point.  It owns **all** user interaction (input/print)
and delegates everything else to the package modules:

    models.py   → data classes (Ingredient, Fridge)
    storage.py  → JSON persistence
    api.py      → HTTP calls to TheMealDB
    logic.py    → pure game logic (rescue scoring, passport, statistics)
    qr_export.py → shopping-list QR codes

Run with:  python main.py
"""

import random

from fridgequest.models import Ingredient, Fridge, VALID_STATUSES
from fridgequest.storage import load_data, save_data
from fridgequest.logic import (
    compute_rescue,
    rank_recipes,
    stamp_passport,
    pick_next_destination,
    compute_statistics,
)
from fridgequest.qr_export import format_shopping_list, generate_shopping_qr


# ═══════════════════════════════════════════════════════════════════════════
# Constants
# ═══════════════════════════════════════════════════════════════════════════

BANNER = """
╔═══════════════════════════════════════╗
║       🧊  F R I D G E Q U E S T      ║
║    Rescue food. Explore cuisines.     ║
╚═══════════════════════════════════════╝
"""

MENU = """
  1. 🧊 Show my fridge
  2. ➕ Add ingredient
  3. ✏️  Change status / remove ingredient
  4. ♻️  Rescue recipe
  5. 🛂 Passport & next destination
  6. 📊 Statistics
  7. 🚪 Exit
"""

# Colour-coded icons for each freshness level.
STATUS_ICONS = {"fresh": "🟢", "soon": "🟡", "urgent": "🔴"}


# ═══════════════════════════════════════════════════════════════════════════
# Display helpers
# ═══════════════════════════════════════════════════════════════════════════

def display_fridge(fridge: Fridge) -> None:
    """Print every ingredient grouped by status, most urgent first."""
    if not fridge.ingredients:
        print("\n  Your fridge is empty! Add some ingredients first.\n")
        return

    print(f"\n  🧊 Your fridge ({len(fridge)} item(s)):")
    print("  " + "─" * 36)
    for status in ("urgent", "soon", "fresh"):
        items = fridge.get_by_status(status)
        if items:
            icon = STATUS_ICONS[status]
            print(f"  {icon} {status.upper()}:")
            for ing in items:
                print(f"      • {ing.name}")
    print()


def display_recipe(recipe: dict, rescued: set, available: set, missing: set) -> None:
    """Pretty-print a recipe together with its rescue analysis."""
    print(f"\n  🍽️  {recipe['name']}  ({recipe['area']} cuisine)")
    print("  " + "─" * 40)
    if rescued:
        print(f"  ♻️  RESCUED  ({len(rescued)}): {', '.join(sorted(rescued))}")
    if available:
        print(f"  ✅ In fridge ({len(available)}): {', '.join(sorted(available))}")
    if missing:
        print(f"  🛒 Missing   ({len(missing)}): {', '.join(sorted(missing))}")
    print()


# ═══════════════════════════════════════════════════════════════════════════
# Interactive flows (one function per menu option)
# ═══════════════════════════════════════════════════════════════════════════

def add_ingredient_flow(fridge: Fridge) -> bool:
    """Prompt the player to add one ingredient to the fridge."""
    name = input("  Ingredient name: ").strip()
    if not name:
        print("  ⚠️  Name cannot be empty.")
        return False

    print(f"  Status options: {', '.join(VALID_STATUSES)}")
    status = input("  Status [fresh]: ").strip().lower() or "fresh"

    if status not in VALID_STATUSES:
        print(f"  ⚠️  Invalid status. Choose from: {', '.join(VALID_STATUSES)}")
        return False

    ingredient = Ingredient(name, status)
    if fridge.add(ingredient):
        print(f"  ✅ Added '{ingredient.name}' as {STATUS_ICONS[status]} {status}.")
        return True

    print(f"  ⚠️  '{name.lower().strip()}' is already in the fridge.")
    return False


def change_or_remove_flow(fridge: Fridge) -> bool:
    """Prompt the player to change an ingredient's status or remove it."""
    if not fridge.ingredients:
        print("\n  Your fridge is empty!\n")
        return False

    display_fridge(fridge)
    name = input("  Which ingredient? ").strip()
    if not name:
        return False

    action = input("  [c]hange status or [r]emove? ").strip().lower()

    if action == "r":
        if fridge.remove(name):
            print(f"  🗑️  Removed '{name}'.")
            return True
        print(f"  ⚠️  '{name}' not found.")
        return False

    if action == "c":
        print(f"  Status options: {', '.join(VALID_STATUSES)}")
        new_status = input("  New status: ").strip().lower()
        try:
            if fridge.change_status(name, new_status):
                print(f"  ✅ '{name}' → {STATUS_ICONS[new_status]} {new_status}.")
                return True
            print(f"  ⚠️  '{name}' not found.")
            return False
        except ValueError as exc:
            print(f"  ⚠️  {exc}")
            return False

    print("  ⚠️  Please choose 'c' or 'r'.")
    return False


# ── "Did you cook it?" shared flow ──────────────────────────────────────

def did_you_cook_flow(
    recipe: dict,
    rescued: set,
    available: set,
    missing: set,
    passport: list,
    history: list,
    fridge: Fridge,
) -> None:
    """Ask whether the player actually cooked the recipe.

    When the answer is *yes*:
      1. Stamp the cuisine area into the passport.
      2. Record rescued ingredients in the cooking history.
      3. Remove every used ingredient (rescued + available) from the fridge.
      4. If anything was missing, show the shopping list and offer a QR code.
    """
    answer = input("  Did you cook it? (y/n): ").strip().lower()
    if answer != "y":
        print("  No worries — maybe next time! 🙂")
        return

    # 1) Passport stamp
    area = recipe["area"]
    if stamp_passport(passport, area):
        print(f"  🛂 New stamp! '{area}' added to your passport! 🎉")
    else:
        print(f"  🛂 '{area}' was already in your passport.")

    # 2) Cooking history
    history.append({
        "recipe": recipe["name"],
        "area": area,
        "rescued": sorted(rescued),
    })

    # 3) Remove used ingredients from the fridge
    used = rescued | available
    for ing_name in used:
        fridge.remove(ing_name)
    if rescued:
        print(f"  ♻️  Rescued {len(rescued)} ingredient(s) from going to waste!")
    if available:
        print(f"  🧊 Used {len(available)} fresh ingredient(s) from the fridge.")

    # 4) Shopping list + optional QR
    if missing:
        print(f"\n  🛒 Shopping list ({len(missing)} item(s)):")
        text = format_shopping_list(sorted(missing))
        # Indent every line for nicer terminal output.
        for line in text.split("\n"):
            print(f"     {line}")

        show_qr = input("\n  Generate QR code for shopping list? (y/n): ").strip().lower()
        if show_qr == "y":
            generate_shopping_qr(sorted(missing))

    print("  🎉 Great job, chef!\n")


# ── Option 4 — Rescue recipe ────────────────────────────────────────────

def rescue_recipe_flow(fridge: Fridge, passport: list, history: list) -> None:
    """Find recipes that rescue the most urgent ingredients from the fridge.

    Steps:
      1. Pick the most urgent ingredient.
      2. Query TheMealDB for recipes containing it.
      3. Fetch full details and rank by rescue potential.
      4. Let the player pick one → "Did you cook it?" flow.
    """
    # Lazy import so options 1–3 still work without 'requests' installed.
    try:
        from fridgequest import api
    except ImportError:
        print("  ⚠️  Install 'requests' first:  pip install requests")
        return

    target = fridge.get_most_urgent()
    if target is None:
        print("\n  Your fridge is empty — add ingredients first!\n")
        return

    print(f"\n  🔍 Searching recipes for '{target.name}' "
          f"({STATUS_ICONS[target.status]} {target.status})…")

    try:
        results = api.search_by_ingredient(target.name)
    except Exception as exc:
        print(f"  ⚠️  API error: {exc}")
        return

    if not results:
        print(f"  😕 No recipes found for '{target.name}'.")
        return

    # Fetch details for at most 5 recipes to keep API calls reasonable.
    print(f"  Found {len(results)} recipe(s). Analysing top candidates…")
    details: list[dict] = []
    for meal in results[:5]:
        try:
            detail = api.get_recipe_details(meal["id"])
            if detail:
                details.append(detail)
        except Exception:
            continue  # skip recipes whose details can't be fetched

    if not details:
        print("  ⚠️  Could not fetch recipe details.")
        return

    # Rank and show the top 3
    ranked = rank_recipes(details, fridge)
    limit = min(3, len(ranked))

    print(f"\n  🏆 Top rescue recipes:")
    for i, (recipe, rescued, available, missing) in enumerate(ranked[:limit], 1):
        print(f"\n  ── Option {i} ──")
        display_recipe(recipe, rescued, available, missing)

    # Let the player choose
    choice = input(f"  Pick a recipe (1-{limit}) or 'n' to skip: ").strip()
    if choice.isdigit() and 1 <= int(choice) <= limit:
        idx = int(choice) - 1
        recipe, rescued, available, missing = ranked[idx]
        did_you_cook_flow(recipe, rescued, available, missing,
                          passport, history, fridge)
    else:
        print("  Skipped.\n")


# ── Option 5 — Passport & next destination ──────────────────────────────

def passport_flow(passport: list, fridge: Fridge, history: list) -> None:
    """Show the passport and suggest a recipe from an unvisited cuisine."""
    try:
        from fridgequest import api
    except ImportError:
        print("  ⚠️  Install 'requests' first:  pip install requests")
        return

    # Display current stamps
    print(f"\n  🛂 Your Passport ({len(passport)} stamp(s)):")
    if passport:
        for area in passport:
            print(f"      🔖 {area}")
    else:
        print("      (No stamps yet — start cooking!)")

    # Fetch all areas and pick a random unvisited one
    try:
        all_areas = api.list_areas()
    except Exception as exc:
        print(f"  ⚠️  API error: {exc}")
        return

    destination = pick_next_destination(all_areas, passport)
    if destination is None:
        print("\n  🏆 AMAZING! You've visited every cuisine in the world! 🌍\n")
        return

    print(f"\n  ✈️  Next destination: {destination}!")
    print(f"  Searching for {destination} recipes…")

    try:
        results = api.search_by_area(destination)
    except Exception as exc:
        print(f"  ⚠️  API error: {exc}")
        return

    if not results:
        print(f"  😕 No recipes found for {destination}.")
        return

    # Pick a random recipe and show its details
    meal = random.choice(results[:10])
    try:
        recipe = api.get_recipe_details(meal["id"])
    except Exception as exc:
        print(f"  ⚠️  API error: {exc}")
        return

    if not recipe:
        print("  ⚠️  Could not fetch recipe details.")
        return

    # Analyse against the fridge
    recipe_set = set(recipe["ingredients"])
    fridge_names = fridge.get_names()
    urgent_or_soon = {i.name for i in fridge.get_by_status("urgent", "soon")}
    rescued, available, missing = compute_rescue(
        recipe_set, fridge_names, urgent_or_soon
    )

    display_recipe(recipe, rescued, available, missing)
    did_you_cook_flow(recipe, rescued, available, missing,
                      passport, history, fridge)


# ── Option 6 — Statistics ───────────────────────────────────────────────

def statistics_flow(history: list, passport: list, fridge: Fridge) -> None:
    """Display a summary of the player's accumulated achievements."""
    stats = compute_statistics(history, passport, fridge)

    print("\n  📊 FridgeQuest Statistics")
    print("  " + "═" * 32)
    print(f"  🍽️  Recipes cooked:      {stats['recipes_cooked']}")
    print(f"  ♻️  Ingredients rescued:  {stats['ingredients_rescued']}")
    print(f"  🌍 Countries visited:    {stats['countries_visited']}")
    print(f"  🧊 Fridge size:          {stats['fridge_size']}")
    print(f"  🔴 Urgent items:         {stats['urgent_count']}")
    if stats["top_rescued"]:
        print(f"  ⭐ Most rescued:         {stats['top_rescued']}")
    if stats["passport"]:
        print(f"  🛂 Passport: {', '.join(stats['passport'])}")
    print()


# ═══════════════════════════════════════════════════════════════════════════
# Main loop
# ═══════════════════════════════════════════════════════════════════════════

def main() -> None:
    """Load data → run the interactive menu → save on every action."""
    print(BANNER)

    # Load persisted state (or start fresh on first run).
    data = load_data()
    fridge = Fridge.from_list(data.get("fridge", []))
    passport: list[str] = data.get("passport", [])
    history: list[dict] = data.get("history", [])

    def _save() -> None:
        """Persist current state to disk after every action."""
        save_data({
            "fridge": fridge.to_list(),
            "passport": passport,
            "history": history,
        })

    while True:
        print(MENU)
        choice = input("  Choose an option (1-7): ").strip()

        if choice == "1":
            display_fridge(fridge)

        elif choice == "2":
            add_ingredient_flow(fridge)

        elif choice == "3":
            change_or_remove_flow(fridge)

        elif choice == "4":
            rescue_recipe_flow(fridge, passport, history)

        elif choice == "5":
            passport_flow(passport, fridge, history)

        elif choice == "6":
            statistics_flow(history, passport, fridge)

        elif choice == "7":
            _save()
            print("\n  💾 Data saved. See you next time, chef! 👋\n")
            break

        else:
            print("  ⚠️  Please enter a number between 1 and 7.")

        # Auto-save after every action so nothing is lost.
        _save()


if __name__ == "__main__":
    main()
