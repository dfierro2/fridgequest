# logic.py
# Calculations for FridgeQuest. No internet, no input, no Streamlit:
# only data in, result out. This makes every function easy to test.

# Basic things most people always have at home.
# They are never shown as "missing", otherwise almost every recipe would need them.
PANTRY_BASICS = {
    "salt", "pepper", "black pepper", "water",
    "olive oil", "vegetable oil", "oil", "sugar",
}


def at_risk_names(fridge):
    # Names of all ingredients that should be used soon
    at_risk = fridge.by_status("urgent") + fridge.by_status("soon")
    return set([ingredient.name for ingredient in at_risk])


def rescued_ingredients(recipe, at_risk):
    # Ingredients of the recipe that are at risk in the fridge (intersection)
    return set(recipe["ingredients"]) & at_risk


def missing_ingredients(recipe, available):
    # Ingredients of the recipe that are not in the fridge (difference)
    return set(recipe["ingredients"]) - available - PANTRY_BASICS


def rank_recipes(recipes, at_risk, available):
    # Best recipes first: most rescued ingredients, then fewest missing ones
    scored = []
    for position in range(len(recipes)):
        recipe = recipes[position]
        rescued = len(rescued_ingredients(recipe, at_risk))
        missing = len(missing_ingredients(recipe, available))

        # Tuple for sorting. The minus sign makes "fewer missing" rank higher
        scored.append((rescued, -missing, position))

    scored.sort(reverse=True)
    return [recipes[position] for rescued, missing, position in scored]


def describe_rescue(recipe, at_risk, available):
    # Short summary for the app, as sorted lists (sets have no fixed order)
    return {
        "rescued": sorted(rescued_ingredients(recipe, at_risk)),
        "missing": sorted(missing_ingredients(recipe, available)),
    }
    
# ---------- Passport ----------

# Flag for each cuisine (countries not in this list get a globe)
AREA_FLAGS = {
    "American": "🇺🇸", "British": "🇬🇧", "Canadian": "🇨🇦", "Chinese": "🇨🇳",
    "Croatian": "🇭🇷", "Dutch": "🇳🇱", "Egyptian": "🇪🇬", "Filipino": "🇵🇭",
    "French": "🇫🇷", "Greek": "🇬🇷", "Indian": "🇮🇳", "Irish": "🇮🇪",
    "Italian": "🇮🇹", "Jamaican": "🇯🇲", "Japanese": "🇯🇵", "Kenyan": "🇰🇪",
    "Malaysian": "🇲🇾", "Mexican": "🇲🇽", "Moroccan": "🇲🇦", "Polish": "🇵🇱",
    "Portuguese": "🇵🇹", "Russian": "🇷🇺", "Spanish": "🇪🇸", "Thai": "🇹🇭",
    "Tunisian": "🇹🇳", "Turkish": "🇹🇷", "Ukrainian": "🇺🇦", "Vietnamese": "🇻🇳",
}


def flag_for(area):
    # Return the flag of a cuisine, or a globe if we do not know it
    return AREA_FLAGS.get(area, "🌍")


def unvisited_areas(all_areas, passport):
    # Countries without a stamp yet (difference of sets), in alphabetical order
    return sorted(set(all_areas) - set(passport))


def passport_progress(all_areas, passport):
    # (stamps collected, total countries) as a tuple
    visited = set(all_areas) & set(passport)
    return (len(visited), len(all_areas))


def record_cooking(data, recipe, rescued):
    # Save a cooked recipe in the history and stamp the passport.
    # Returns True if this country is a new stamp.
    data["history"].append({
        "recipe": recipe["name"],
        "area": recipe["area"],
        "rescued": rescued,
    })

    if recipe["area"] in data["passport"]:
        return False

    data["passport"].append(recipe["area"])
    return True


# ---------- Statistics ----------

def most_common(items):
    # The item that appears most often, or None if the list is empty
    counts = {}
    for item in items:
        counts[item] = counts.get(item, 0) + 1

    best = None
    for item in counts:
        if best is None or counts[item] > counts[best]:
            best = item
    return best


def get_stats(data):
    # All numbers for the "My progress" tab in one dictionary
    history = data["history"]

    all_rescued = []
    for entry in history:
        all_rescued.extend(entry["rescued"])

    return {
        "cooked": len(history),
        "rescued": len(all_rescued),
        "favorite_area": most_common([entry["area"] for entry in history]),
        "top_rescued": most_common(all_rescued),
    }    