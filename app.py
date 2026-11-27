"""
🧊 FridgeQuest — Streamlit web app.

Streamlit re-runs this entire script from top to bottom on every user
interaction (button click, selectbox change, etc.).  That is why we
store all data in st.session_state and cache API calls with
@st.cache_data — otherwise we would reload the JSON and re-fetch the
API on every single click.
"""

import streamlit as st

from fridgequest.models import Ingredient, Fridge, VALID_STATUSES
from fridgequest.storage import load_data, save_data
from fridgequest.api import (
    list_ingredients,
    list_areas,
    search_by_ingredient,
    search_by_area,
    get_recipe_details,
)
from fridgequest.logic import (
    compute_rescue,
    rank_recipes,
    stamp_passport,
    compute_statistics,
)
from fridgequest.qr_export import create_shopping_qr

# Page config (must be the first Streamlit command)

st.set_page_config(page_title="FridgeQuest", page_icon="🧊")


# Session state initialisation ────────────────────────────────────────
# We load from disk only once.  After that, session_state keeps the data
# alive across reruns so we don't re-read the file on every click.

if "data" not in st.session_state:
    st.session_state.data = load_data()

if "fridge" not in st.session_state:
    st.session_state.fridge = Fridge.from_list(st.session_state.data.get("fridge", []))

# Index for browsing through recipe results in the Cook tab
if "recipe_index" not in st.session_state:
    st.session_state.recipe_index = 0


# ── Helpers ──────────────────────────────────────────────────────────────

STATUS_ICONS = {"fresh": "🟢", "soon": "🟡", "urgent": "🔴"}

# Country flags used next to cuisine names in the UI
AREA_FLAGS = {
    "American": "🇺🇸",
    "British": "🇬🇧",
    "Canadian": "🇨🇦",
    "Chinese": "🇨🇳",
    "Croatian": "🇭🇷",
    "Dutch": "🇳🇱",
    "Egyptian": "🇪🇬",
    "Filipino": "🇵🇭",
    "French": "🇫🇷",
    "Greek": "🇬🇷",
    "Indian": "🇮🇳",
    "Irish": "🇮🇪",
    "Italian": "🇮🇹",
    "Jamaican": "🇯🇲",
    "Japanese": "🇯🇵",
    "Kenyan": "🇰🇪",
    "Malaysian": "🇲🇾",
    "Mexican": "🇲🇽",
    "Moroccan": "🇲🇦",
    "Norwegian": "🇳🇴",
    "Polish": "🇵🇱",
    "Portuguese": "🇵🇹",
    "Russian": "🇷🇺",
    "Spanish": "🇪🇸",
    "Thai": "🇹🇭",
    "Tunisian": "🇹🇳",
    "Turkish": "🇹🇷",
    "Ukrainian": "🇺🇦",
    "Vietnamese": "🇻🇳",
}


def flag_for(area):
    """Return the flag emoji for a cuisine area, or a globe if unknown."""
    return AREA_FLAGS.get(area, "🌍")


def save_fridge(fridge):
    """Write the current fridge, passport and history to disk."""
    data = st.session_state.data
    data["fridge"] = fridge.to_list()
    save_data(data)


# ── Cached API wrappers ─────────────────────────────────────────────────
# @st.cache_data tells Streamlit to call the function once and reuse the
# result on every rerun, so we don't hammer the API on every click.


@st.cache_data(show_spinner="Loading ingredients…")
def cached_ingredient_names():
    """Fetch all ingredient names from the API (cached)."""
    return list_ingredients()


@st.cache_data(show_spinner="Loading countries…")
def cached_areas():
    """Fetch all cuisine areas from the API (cached)."""
    return list_areas()


@st.cache_data(show_spinner="Searching recipes…")
def cached_search_by_ingredient(name):
    """Search recipes by ingredient (cached)."""
    return search_by_ingredient(name)


@st.cache_data(show_spinner="Searching recipes…")
def cached_search_by_area(area):
    """Search recipes by area (cached)."""
    return search_by_area(area)


@st.cache_data(show_spinner="Loading recipe details…")
def cached_recipe_details(meal_id):
    """Fetch full details for one recipe (cached)."""
    return get_recipe_details(meal_id)


def fetch_full_recipes(summary_list, limit=8):
    """Fetch full recipe dicts for up to 'limit' meal summaries."""
    recipes = []
    for item in summary_list[:limit]:
        detail = cached_recipe_details(item["id"])
        if detail is not None:
            recipes.append(detail)
    return recipes


# ── Tab 1: Fridge ────────────────────────────────────────────────────────

STATUS_HEADERS = {
    "urgent": "🔴 Urgent",
    "soon": "🟡 Use soon",
    "fresh": "🟢 Fresh",
}

FALLBACK_INGREDIENTS = [
    "butter",
    "cheese",
    "chicken",
    "cream",
    "eggs",
    "flour",
    "garlic",
    "lemon",
    "milk",
    "onion",
    "pasta",
    "potatoes",
    "rice",
    "salmon",
    "spinach",
    "tomatoes",
]


def show_fridge_tab():
    """Render the Fridge tab: add ingredients and manage their freshness."""
    fridge = st.session_state.fridge

    # Load official ingredient names so user input always matches recipes
    try:
        ingredient_options = cached_ingredient_names()
    except Exception:
        st.warning(
            "Could not load ingredient list from the internet. Using basic list."
        )
        ingredient_options = FALLBACK_INGREDIENTS

    if not ingredient_options:
        ingredient_options = FALLBACK_INGREDIENTS

    col_name, col_status = st.columns(2)
    with col_name:
        chosen_name = st.selectbox("Ingredient", ingredient_options)
    with col_status:
        chosen_status = st.selectbox("Status", list(VALID_STATUSES))

    if st.button("Add"):
        new_item = Ingredient(chosen_name, chosen_status)
        if fridge.add(new_item):
            save_fridge(fridge)
            st.success(
                f"Added {chosen_name} ({STATUS_ICONS[chosen_status]} {chosen_status})."
            )
        else:
            st.warning(f"{chosen_name} is already in your fridge.")

    if len(fridge) == 0:
        st.info("Your fridge is empty. Add something to get started!")
        return

    # Show ingredients grouped by urgency: urgent -> soon -> fresh
    for status in ("urgent", "soon", "fresh"):
        items = fridge.get_by_status(status)
        if not items:
            continue

        st.subheader(STATUS_HEADERS[status])
        for ing in items:
            with st.container(border=True):
                col_left, col_right = st.columns(2)
                with col_left:
                    st.write(f"{STATUS_ICONS[ing.status]} **{ing.name}**")
                    if st.button("✕", key=f"remove_{ing.name}"):
                        fridge.remove(ing.name)
                        save_fridge(fridge)
                        st.rerun()
                with col_right:
                    current_idx = VALID_STATUSES.index(ing.status)
                    new_status = st.selectbox(
                        "Change status",
                        list(VALID_STATUSES),
                        index=current_idx,
                        key=f"status_{ing.name}",
                        label_visibility="collapsed",
                    )
                    if new_status != ing.status:
                        fridge.change_status(ing.name, new_status)
                        save_fridge(fridge)
                        st.rerun()


# ── Tab 2: Cook ──────────────────────────────────────────────────────────


def record_meal(recipe, rescued_set):
    """Save the cooked meal, stamp the passport, and remove rescued items."""
    data = st.session_state.data
    fridge = st.session_state.fridge

    passport = data.get("passport", [])
    history = data.get("history", [])

    is_new_stamp = stamp_passport(passport, recipe["area"])

    history.append(
        {
            "recipe": recipe["name"],
            "area": recipe["area"],
            "rescued": sorted(rescued_set),
        }
    )

    for ing_name in rescued_set:
        fridge.remove(ing_name)

    data["passport"] = passport
    data["history"] = history
    save_fridge(fridge)
    return is_new_stamp


def show_recipe_card(recipe, rescued_set, missing_set, total_count):
    """Render one recipe card with photo, rescue info, instructions and buttons."""
    area = recipe["area"]
    flag = flag_for(area)

    with st.container(border=True):
        col_photo, col_info = st.columns(2)

        with col_photo:
            if recipe.get("thumb"):
                st.image(recipe["thumb"])

        with col_info:
            st.subheader(recipe["name"])
            st.write(f"{flag} {area}")

            if rescued_set:
                saved_text = ", ".join(sorted(rescued_set))
                st.success(f"♻️ Saves: {saved_text}")
            else:
                st.info("♻️ Saves: none of your at-risk items")

            if missing_set:
                missing_text = ", ".join(sorted(missing_set))
                st.warning(f"🛒 Missing: {missing_text}")
            else:
                st.success("🛒 You have all ingredients!")

        with st.expander("📖 Instructions"):
            st.write(recipe.get("instructions", "No instructions available."))

        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("I cooked this!"):
                is_new = record_meal(recipe, rescued_set)
                if is_new:
                    st.balloons()
                    st.success(f"🎉 New stamp: {flag} {area}!")
                else:
                    st.success(
                        f" Meal saved! ({flag} {area} was already in your passport)"
                    )
        with col_btn2:
            if total_count > 1:
                if st.button("Show another"):
                    st.session_state.recipe_index = (
                        st.session_state.recipe_index + 1
                    ) % total_count
                    st.rerun()

        if missing_set:
            if st.button("Shopping list QR"):
                qr_path = create_shopping_qr(sorted(missing_set))
                st.image(qr_path, caption="Scan for your shopping list", width=220)


def show_cook_tab():
    """Render the Cook tab with Rescue and Explore modes."""
    fridge = st.session_state.fridge
    passport = st.session_state.data.get("passport", [])

    mode = st.radio("Choose a mode", ["♻️ Rescue", "🌍 Explore"], horizontal=True)

    summaries = []

    if mode == "♻️ Rescue":
        target = fridge.get_most_urgent()
        if target is None:
            st.info("Nothing needs to be rescued right now 🎉")
            return

        st.write(
            f"Looking for recipes with **{target.name}** "
            f"({STATUS_ICONS[target.status]} {target.status})"
        )
        try:
            summaries = cached_search_by_ingredient(target.name)
        except Exception:
            st.warning(
                "Could not reach the recipe service. Check your internet connection."
            )
            return

    else:
        try:
            all_areas = cached_areas()
        except Exception:
            st.warning(
                "Could not reach the recipe service. Check your internet connection."
            )
            return

        unvisited = sorted([a for a in all_areas if a not in passport])
        if not unvisited:
            st.success("🎉 You visited every country!")
            return

        area_labels = [f"{flag_for(a)} {a}" for a in unvisited]
        chosen_label = st.selectbox("Pick a country to explore", area_labels)
        chosen_idx = area_labels.index(chosen_label)
        chosen_area = unvisited[chosen_idx]

        try:
            summaries = cached_search_by_area(chosen_area)
        except Exception:
            st.warning(
                "Could not reach the recipe service. Check your internet connection."
            )
            return

    if not summaries:
        st.info("No recipes found, try another option.")
        return

    try:
        full_recipes = fetch_full_recipes(summaries)
    except Exception:
        st.warning(
            "Could not reach the recipe service. Check your internet connection."
        )
        return

    if not full_recipes:
        st.info("No recipes found, try another option.")
        return

    ranked = rank_recipes(full_recipes, fridge)
    if not ranked:
        st.info("No recipes found, try another option.")
        return

    # Keep recipe_index within bounds when switching modes or ingredients
    idx = st.session_state.recipe_index % len(ranked)
    recipe, rescued_set, _available_set, missing_set = ranked[idx]

    show_recipe_card(recipe, rescued_set, missing_set, len(ranked))


# ── Tab 3: Progress ──────────────────────────────────────────────────────


def get_favorite_area(history):
    """Return the most frequently cooked cuisine area, or None if empty."""
    if not history:
        return None

    counts = {}
    for entry in history:
        area = entry.get("area")
        if area:
            counts[area] = counts.get(area, 0) + 1

    best_area = None
    best_count = 0
    for area, count in counts.items():
        if count > best_count:
            best_area = area
            best_count = count
    return best_area


def show_progress_tab():
    """Render the Progress tab: statistics, passport stamps, and meal history."""
    data = st.session_state.data
    fridge = st.session_state.fridge
    history = data.get("history", [])
    passport = data.get("passport", [])

    stats = compute_statistics(history, passport, fridge)

    try:
        all_areas = cached_areas()
    except Exception:
        all_areas = sorted(AREA_FLAGS.keys())

    if not all_areas:
        all_areas = sorted(AREA_FLAGS.keys())

    # Top row: three metrics (the only place with 3 columns)
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Meals cooked", stats["recipes_cooked"])
    with col2:
        st.metric("Ingredients rescued", stats["ingredients_rescued"])
    with col3:
        st.metric(
            "Countries visited", f"{stats['countries_visited']} / {len(all_areas)}"
        )

    # Favorite cuisine & most rescued ingredient
    st.subheader("⭐ Highlights")
    fav_area = get_favorite_area(history)
    top_rescued = stats["top_rescued"]

    if not history:
        st.info(
            "Cook your first recipe to see your favorite cuisine and top rescued ingredient!"
        )
    else:
        col_fav, col_top = st.columns(2)
        with col_fav:
            if fav_area:
                st.write(f"**Favorite cuisine:** {flag_for(fav_area)} {fav_area}")
            else:
                st.write("**Favorite cuisine:** Not enough data yet")
        with col_top:
            if top_rescued:
                st.write(f"**Most rescued ingredient:** ♻️ {top_rescued}")
            else:
                st.write("**Most rescued ingredient:** None rescued yet")

    # Culinary passport
    st.subheader("🛂 Culinary Passport")
    with st.container(border=True):
        col_left, col_right = st.columns(2)
        sorted_areas = sorted(all_areas)
        half = (len(sorted_areas) + 1) // 2

        with col_left:
            for area in sorted_areas[:half]:
                if area in passport:
                    st.write(f"{flag_for(area)} **{area}**")
                else:
                    st.write(f"⬜ {area}")

        with col_right:
            for area in sorted_areas[half:]:
                if area in passport:
                    st.write(f"{flag_for(area)} **{area}**")
                else:
                    st.write(f"⬜ {area}")

    # Last 5 cooked meals
    st.subheader("🍽️ Last 5 cooked meals")
    if not history:
        st.info("No meals cooked yet. Pick a recipe in the Cook tab!")
    else:
        recent_meals = list(reversed(history[-5:]))
        for meal in recent_meals:
            area = meal.get("area", "Unknown")
            rescued_list = meal.get("rescued", [])
            if rescued_list:
                rescued_str = ", ".join(rescued_list)
                st.write(
                    f"• **{meal.get('recipe', 'Meal')}** ({flag_for(area)} {area}) "
                    f"— rescued: {rescued_str}"
                )
            else:
                st.write(
                    f"• **{meal.get('recipe', 'Meal')}** ({flag_for(area)} {area})"
                )


# ── Title ────────────────────────────────────────────────────────────────

st.title("🧊 FridgeQuest")
st.caption("Rescue food, explore cuisines, collect passport stamps!")

tab_fridge, tab_cook, tab_progress = st.tabs(["🧊 Fridge", "🍳 Cook", "📊 My progress"])

with tab_fridge:
    show_fridge_tab()

with tab_cook:
    show_cook_tab()

with tab_progress:
    show_progress_tab()
