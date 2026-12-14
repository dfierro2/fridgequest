"""
FridgeQuest in the terminal.
Start with: python main.py
"""

import random

from fridgequest import api
from fridgequest.models import Ingredient, Fridge, VALID_STATUSES
from fridgequest.storage import load_data, save_data
from fridgequest.logic import (
    compute_rescue,
    rescue_suggestions,
    take_turns,
    stamp_passport,
    pick_next_destination,
    compute_statistics,
    countries_with_recipes,
    recipes_from_country,
)
from fridgequest.qr_export import shopping_list_text, print_shopping_qr

MENU = """
  1. Show my fridge
  2. Add ingredient
  3. Change status / remove ingredient
  4. Rescue recipe
  5. Passport & next destination
  6. Statistics
  7. Exit
"""

STATUS_ICONS = {"fresh": "🟢", "soon": "🟡", "urgent": "🔴"}


def save(fridge, pantry, passport, history):
    """Saves the fridge, pantry, passport and history in the JSON file."""
    save_data({"fridge": fridge.to_list(), "pantry": pantry,
               "passport": passport, "history": history})


def show_fridge(fridge):
    """Prints all ingredients, the most urgent first."""
    if len(fridge) == 0:
        print("\n  Your fridge is empty! Add some ingredients first.\n")
        return

    print(f"\n  Your fridge ({len(fridge)} items):")
    for status in ["urgent", "soon", "fresh"]:
        for ingredient in fridge.get_by_status(status):
            print(f"    {STATUS_ICONS[status]} {ingredient.name}")
    print()


def show_recipe(recipe, rescued, available, missing):
    """Prints one recipe: what it rescues, what we have and what is missing."""
    print(f"\n  {recipe['name']} ({recipe['area']})")
    if rescued:
        print(f"    Rescued:     {', '.join(sorted(rescued))}")
    if available:
        print(f"    From fridge: {', '.join(sorted(available))}")
    if missing:
        print(f"    Missing:     {', '.join(sorted(missing))}")


def add_ingredient(fridge):
    """Asks for a name and a status and puts the ingredient in the fridge."""
    name = input("  Ingredient name: ").strip()
    if name == "":
        print("  Name cannot be empty.")
        return

    status = input(f"  Status {VALID_STATUSES} [fresh]: ").strip().lower() or "fresh"
    if status not in VALID_STATUSES:
        print(f"  Invalid status. Choose from: {', '.join(VALID_STATUSES)}")
        return

    if fridge.add(Ingredient(name, status)):
        print(f"  Added {name.lower()} as {status}.")
    else:
        print(f"  {name.lower()} is already in the fridge.")


def change_or_remove(fridge):
    """Asks for an ingredient and changes its status or removes it."""
    if len(fridge) == 0:
        print("\n  Your fridge is empty!\n")
        return

    show_fridge(fridge)
    name = input("  Which ingredient? ").strip()
    action = input("  [c]hange status or [r]emove? ").strip().lower()

    if action == "r":
        if fridge.remove(name):
            print(f"  Removed {name}.")
        else:
            print(f"  {name} not found.")
    elif action == "c":
        new_status = input(f"  New status {VALID_STATUSES}: ").strip().lower()
        if new_status not in VALID_STATUSES:
            print("  Invalid status.")
        elif fridge.change_status(name, new_status):
            print(f"  {name} is now {new_status}.")
        else:
            print(f"  {name} not found.")
    else:
        print("  Please choose 'c' or 'r'.")


def did_you_cook(recipe, rescued, available, missing, passport, history, fridge):
    """Asks if you cooked the recipe and updates passport, history and fridge."""
    answer = input("  Did you cook it? (y/n): ").strip().lower()
    if answer != "y":
        print("  Maybe next time!")
        return

    if stamp_passport(passport, recipe["area"]):
        print(f"  New passport stamp: {recipe['area']}!")

    history.append({
        "recipe": recipe["name"],
        "area": recipe["area"],
        "rescued": sorted(rescued),
        "from_fridge": sorted(available),
        "thumb": recipe.get("thumb", ""),
    })

    # Everything we used is gone from the fridge now
    for name in rescued | available:
        fridge.remove(name)
    if rescued:
        print(f"  You rescued {len(rescued)} ingredient(s) from the bin!")

    if missing:
        print()
        for line in shopping_list_text(missing).split("\n"):
            print(f"    {line}")
        if input("\n  Show the shopping list as QR code? (y/n): ").strip().lower() == "y":
            print_shopping_qr(missing)


def rescue_recipe(fridge, pantry, passport, history):
    """Shows the first 3 rescue recipes and lets you pick one."""
    if len(fridge) == 0:
        print("\n  Your fridge is empty. Add ingredients first!\n")
        return

    print("\n  Loading recipes...")
    try:
        all_recipes = api.get_all_recipes()
    except Exception as error:
        print(f"  Could not load recipes: {error}")
        return

    suggestions = take_turns(rescue_suggestions(all_recipes, fridge, set(pantry)))
    if not suggestions:
        print("  No recipe uses your ingredients. Try adding more!")
        return

    top = suggestions[:3]
    for number, (recipe, rescued, available, missing) in enumerate(top, start=1):
        print(f"\n  Option {number}:")
        show_recipe(recipe, rescued, available, missing)

    choice = input(f"\n  Pick a recipe (1-{len(top)}) or 'n' to skip: ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(top):
        recipe, rescued, available, missing = top[int(choice) - 1]
        did_you_cook(recipe, rescued, available, missing, passport, history, fridge)


def passport_menu(passport, fridge, history):
    """Shows the passport and suggests a recipe from a new country."""
    print(f"\n  Your passport ({len(passport)} stamps):")
    for country in passport:
        print(f"    {country}")
    if not passport:
        print("    No stamps yet, start cooking!")

    print("\n  Loading recipes...")
    try:
        all_recipes = api.get_all_recipes()
    except Exception as error:
        print(f"  Could not load recipes: {error}")
        return

    destination = pick_next_destination(countries_with_recipes(all_recipes), passport)
    if destination is None:
        print("\n  You cooked from every country!\n")
        return

    print(f"\n  Next destination: {destination}!")
    recipe = random.choice(recipes_from_country(all_recipes, destination))

    urgent_or_soon = {i.name for i in fridge.get_by_status("urgent", "soon")}
    rescued, available, missing = compute_rescue(
        set(recipe["ingredients"]), fridge.get_names(), urgent_or_soon
    )
    show_recipe(recipe, rescued, available, missing)
    did_you_cook(recipe, rescued, available, missing, passport, history, fridge)


def show_statistics(history, passport, fridge):
    """Prints the numbers: recipes cooked, food rescued, countries and more."""
    stats = compute_statistics(history, passport, fridge)
    print("\n  Statistics")
    print(f"    Recipes cooked:      {stats['recipes_cooked']}")
    print(f"    Ingredients rescued: {stats['ingredients_rescued']}")
    print(f"    Countries visited:   {stats['countries_visited']}")
    print(f"    Fridge size:         {stats['fridge_size']}")
    print(f"    Urgent items:        {stats['urgent_count']}")
    if stats["top_rescued"]:
        print(f"    Most rescued:        {stats['top_rescued']}")
    print()


def main():
    """Starts the program: loads the data and shows the menu until you exit."""
    print("\n  FRIDGEQUEST: rescue food, explore countries")

    data = load_data()
    fridge = Fridge.from_list(data["fridge"])
    pantry = data["pantry"]
    passport = data["passport"]
    history = data["history"]

    while True:
        print(MENU)
        choice = input("  Choose an option (1-7): ").strip()

        if choice == "1":
            show_fridge(fridge)
        elif choice == "2":
            add_ingredient(fridge)
        elif choice == "3":
            change_or_remove(fridge)
        elif choice == "4":
            rescue_recipe(fridge, pantry, passport, history)
        elif choice == "5":
            passport_menu(passport, fridge, history)
        elif choice == "6":
            show_statistics(history, passport, fridge)
        elif choice == "7":
            save(fridge, pantry, passport, history)
            print("\n  Data saved. See you next time!\n")
            break
        else:
            print("  Please enter a number between 1 and 7.")

        # Save after every action, so nothing gets lost
        save(fridge, pantry, passport, history)


if __name__ == "__main__":
    main()
