"""
FridgeQuest web app. Start with: streamlit run app.py

Streamlit runs this whole file again after every click. That is why we
keep our data in st.session_state and use @st.cache_data, so the
recipes are only downloaded once.
"""

import os
import random

import streamlit as st

from fridgequest.models import Ingredient, Fridge, VALID_STATUSES
from fridgequest.storage import load_data, save_data
from fridgequest.api import (
    list_ingredients,
    get_all_recipes,
    ingredient_image_url,
    ingredient_has_picture,
)
from fridgequest.logic import (
    rank_recipes,
    rescue_suggestions,
    take_turns,
    favorite_country,
    stamp_passport,
    pick_next_destination,
    countries_with_recipes,
    recipes_from_country,
    compute_statistics,
)
from fridgequest.qr_export import create_shopping_qr, shopping_list_text, get_app_url

st.set_page_config(page_title="FridgeQuest", page_icon="🧊", layout="centered")

# style.css is in the same folder as this file
STYLE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "style.css")


# Shopping list page (opened from the QR code on the phone)

def show_shopping_page(items):
    """Shows only the shopping list with a copy button (st.code has one built in)."""
    st.title("🛒 Shopping list")
    st.caption("Tap the copy icon in the box and paste the list into your notes.")
    st.code(shopping_list_text(items), language=None)


def app_url_for_phone():
    """Finds the address the phone should open.

    st.context.url is the address in the browser right now.
    Online (on Streamlit Cloud) we can use it directly.
    On "localhost" the phone can't reach it, so we use the
    computer's address in the Wi-Fi instead.
    """
    if st.context.url is None:
        return get_app_url()
    url = st.context.url.split("?")[0].rstrip("/")
    if "localhost" in url or "127.0.0.1" in url:
        return get_app_url()
    return url


# If the link has "?list=..." we show the shopping list page and stop here,
# so the rest of the app (fridge, recipes, ...) is not shown on the phone.
if "list" in st.query_params:
    items = [i for i in st.query_params["list"].split(",") if i]
    show_shopping_page(items)
    st.stop()

# Load the colors and the layout from style.css

with open(STYLE_FILE, encoding="utf-8") as file:
    st.markdown(f"<style>{file.read()}</style>", unsafe_allow_html=True)


# Start values. They are only set the first time a visitor opens the page.

if "data" not in st.session_state:
    st.session_state.data = load_data()

if "fridge" not in st.session_state:
    st.session_state.fridge = Fridge.from_list(
        st.session_state.data.get("fridge", [])
    )

if "recipe_index" not in st.session_state:
    st.session_state.recipe_index = 0


# Fixed values

STATUS_LABELS = {"urgent": "Use now", "soon": "Use soon", "fresh": "Fresh"}

# Flags for every country that has recipes in TheMealDB
COUNTRY_FLAGS = {
    "Afghanistan": "🇦🇫", "Albania": "🇦🇱", "Algeria": "🇩🇿", "Andorra": "🇦🇩",
    "Angola": "🇦🇴", "Antigua and Barbuda": "🇦🇬", "Argentina": "🇦🇷", "Armenia": "🇦🇲",
    "Aruba": "🇦🇼", "Australia": "🇦🇺", "Austria": "🇦🇹", "Azerbaijan": "🇦🇿",
    "Bahamas": "🇧🇸", "Bangladesh": "🇧🇩", "Barbados": "🇧🇧", "Belgium": "🇧🇪",
    "Botswana": "🇧🇼", "Brazil": "🇧🇷", "Bulgaria": "🇧🇬", "Cambodia": "🇰🇭",
    "Canada": "🇨🇦", "Cayman Islands": "🇰🇾", "Chile": "🇨🇱", "China": "🇨🇳",
    "Colombia": "🇨🇴", "Costa Rica": "🇨🇷", "Croatia": "🇭🇷", "Cuba": "🇨🇺",
    "Denmark": "🇩🇰", "Dominica": "🇩🇲", "Egypt": "🇪🇬", "Estonia": "🇪🇪",
    "France": "🇫🇷", "Greece": "🇬🇷", "India": "🇮🇳",
    "Ireland": "🇮🇪", "Italy": "🇮🇹", "Jamaica": "🇯🇲", "Japan": "🇯🇵",
    "Kenya": "🇰🇪", "Laos": "🇱🇦", "Malaysia": "🇲🇾", "Mexico": "🇲🇽",
    "Morocco": "🇲🇦", "Netherlands": "🇳🇱", "Norway": "🇳🇴", "Philippines": "🇵🇭",
    "Poland": "🇵🇱", "Portugal": "🇵🇹", "Russia": "🇷🇺", "Saudi Arabia": "🇸🇦",
    "Slovakia": "🇸🇰", "Spain": "🇪🇸", "Syria": "🇸🇾", "Thailand": "🇹🇭",
    "Tunisia": "🇹🇳", "Turkey": "🇹🇷", "Ukraine": "🇺🇦", "United Kingdom": "🇬🇧",
    "United States": "🇺🇸", "Uruguay": "🇺🇾", "Venezuela": "🇻🇪", "Vietnam": "🇻🇳",
}

FALLBACK_INGREDIENTS = [
    "butter", "cheese", "chicken", "cream", "eggs", "flour", "garlic",
    "lemon", "milk", "onion", "pasta", "potatoes", "rice", "salmon",
    "spinach", "tomatoes",
]


def flag_for(area):
    """Gets the flag of a country, or a globe if we don't have it."""
    return COUNTRY_FLAGS.get(area, "🌍")


def running_online():
    """Checks where the app runs: True on Streamlit Cloud, False on my own computer."""
    url = st.context.url or ""
    return "localhost" not in url and "127.0.0.1" not in url


def save_all():
    """Saves the data in the JSON file, but only on my own computer.

    Online every visitor keeps their data only in st.session_state,
    so people don't overwrite each other's fridge.
    """
    if not running_online():
        save_data(st.session_state.data)


def save_fridge(fridge):
    """Puts the fridge into the data and saves it."""
    data = st.session_state.data
    data["fridge"] = fridge.to_list()
    save_all()


# Cached functions: Streamlit remembers the result, so we ask the API only once

@st.cache_data(show_spinner="Loading ingredients...")
def cached_ingredient_names():
    """Gets the ingredient names and remembers them."""
    return list_ingredients()


@st.cache_data(show_spinner="Loading all recipes (only the first time)...")
def cached_all_recipes():
    """Gets all recipes and remembers them."""
    return get_all_recipes()


@st.cache_data(show_spinner=False)
def cached_has_picture(name):
    """Checks if an ingredient has a picture and remembers the answer."""
    return ingredient_has_picture(name)


def picture_html(name, picture_class="", letter_class="letter"):
    """Shows the picture of an ingredient, or its first letter if there is none.
    The two classes are the names of the styles in style.css.
    """
    if cached_has_picture(name):
        return f'<img class="{picture_class}" src="{ingredient_image_url(name)}">'
    return f'<span class="{letter_class}">{name[0].upper()}</span>'


def get_pantry():
    """Gets the things you have at home outside the fridge (sugar, flour, oil...)."""
    return set(st.session_state.data.get("pantry", []))


def save_pantry(pantry):
    """Puts the pantry into the data and saves it."""
    data = st.session_state.data
    data["pantry"] = sorted(pantry)
    save_all()


# Tab 1: Fridge

def show_fridge_tab():
    """Shows the Fridge tab: add food, see what to cook first and change the status."""
    fridge = st.session_state.fridge

    st.markdown('<div class="section-title">My fridge</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-text">Add what you have and mark what has to be used first.</div>',
                unsafe_allow_html=True)

    try:
        ingredient_options = cached_ingredient_names()
    except Exception:
        ingredient_options = FALLBACK_INGREDIENTS
    if not ingredient_options:
        ingredient_options = FALLBACK_INGREDIENTS

    # Add form: ingredient, status and button in one row
    with st.container(border=True):
        col_name, col_status, col_btn = st.columns([2.2, 1.3, 1], vertical_alignment="bottom")
        with col_name:
            chosen_name = st.selectbox("Add to your fridge", ingredient_options, index=None,
                                       placeholder="Search an ingredient...",
                                       key="add_ingredient_name")
        with col_status:
            chosen_status = st.selectbox("Status", list(VALID_STATUSES),
                                         key="add_ingredient_status",
                                         format_func=STATUS_LABELS.get)
        with col_btn:
            if st.button("Add", width="stretch", type="primary"):
                if chosen_name is None:
                    st.warning("Pick an ingredient first.")
                elif fridge.add(Ingredient(chosen_name, chosen_status)):
                    save_fridge(fridge)
                    st.rerun()
                else:
                    st.warning(f"{chosen_name} is already in your fridge.")

    if len(fridge) == 0:
        st.markdown(
            '<div class="empty-box"><div class="big">🧊</div>'
            '<b>Your fridge is empty</b>'
            'Add a few ingredients above and FridgeQuest will find recipes for them.</div>',
            unsafe_allow_html=True,
        )
        show_pantry(ingredient_options)
        return

    # Overview: how much of the fridge is in each group
    st.markdown(overview_html(fridge), unsafe_allow_html=True)

    # Card with the things that should be cooked first, one tile each
    to_rescue = fridge.get_by_status("urgent", "soon")
    if to_rescue:
        tiles = ""
        for ing in to_rescue:
            tiles += (
                f'<div class="tip-tile">{picture_html(ing.name)}'
                f'<div class="tip-name">{ing.name.capitalize()}</div>'
                f'<span class="tip-status tip-status-{ing.status}">'
                f'{STATUS_LABELS[ing.status]}</span></div>'
            )
        st.markdown(
            f'<div class="tip-box"><div class="tip-head">'
            f'<span class="tip-title">Cook these first</span>'
            f'<span class="tip-text">Rescue mode in Cook has recipes for them</span></div>'
            f'<div class="tip-tiles">{tiles}</div></div>',
            unsafe_allow_html=True,
        )

    for status in ("urgent", "soon", "fresh"):
        items = fridge.get_by_status(status)
        if not items:
            continue

        st.markdown(f'<div class="status-header">{STATUS_LABELS[status]}</div>',
                    unsafe_allow_html=True)

        for ing in items:
            # The key gives the card a CSS class, so it gets a colored border
            card_key = f"fridge-{status}-{ing.name.replace(' ', '_')}"
            with st.container(border=True, key=card_key):
                col_img, col_name, col_status, col_del = st.columns(
                    [0.55, 1.6, 2.6, 0.45], vertical_alignment="center")
                with col_img:
                    st.markdown(picture_html(ing.name, "ing-thumb", "ing-thumb-letter"),
                                unsafe_allow_html=True)
                with col_name:
                    st.markdown(f'<div class="ing-name">{ing.name.capitalize()}</div>',
                                unsafe_allow_html=True)
                with col_status:
                    new_status = st.segmented_control(
                        "status", list(VALID_STATUSES)[::-1], default=ing.status,
                        key=f"status_{ing.name}", label_visibility="collapsed",
                        format_func=STATUS_LABELS.get,
                    )
                    # None means the user clicked the active button again
                    if new_status and new_status != ing.status:
                        fridge.change_status(ing.name, new_status)
                        save_fridge(fridge)
                        st.rerun()
                with col_del:
                    if st.button("", icon=":material/delete:", key=f"del_{ing.name}",
                                 help="Remove from fridge"):
                        fridge.remove(ing.name)
                        save_fridge(fridge)
                        st.rerun()

    show_pantry(ingredient_options)


def pantry_chip_html(name):
    """Builds a small round chip with the picture (or first letter) and the name."""
    return f'<span class="pantry-chip">{picture_html(name)}{name.capitalize()}</span>'


def overview_html(fridge):
    """Builds the bar in three colors and the numbers below it.
    Every part of the bar is as wide as its share of the fridge.
    """
    counts = fridge.status_counts()
    bar = ""
    legend = ""
    for status in ("urgent", "soon", "fresh"):
        if counts[status] > 0:
            percent = counts[status] / len(fridge) * 100
            bar += f'<div class="{status}" style="width: {percent}%"></div>'
        legend += (f'<span><span class="dot dot-{status}"></span>'
                   f'<b>{counts[status]}</b>{STATUS_LABELS[status]}</span>')
    return (f'<div class="overview"><div class="overview-bar">{bar}</div>'
            f'<div class="overview-legend">{legend}</div></div>')


def show_pantry(ingredient_options):
    """Shows the pantry box, where you can add or remove things like sugar.
    They never go on the shopping list.
    """
    pantry = get_pantry()

    with st.container(key="pantry-box"):
        st.markdown(
            '<div class="pantry-title">My pantry</div>'
            '<div class="pantry-text">Things you have at home that don\'t go bad quickly, '
            'like sugar, flour or oil. They never end up on your shopping list.</div>',
            unsafe_allow_html=True,
        )

        if pantry:
            chips = ""
            for name in sorted(pantry):
                chips += pantry_chip_html(name)
            st.markdown(f'<div class="pantry-chips">{chips}</div>', unsafe_allow_html=True)

        # All ingredients plus the ones already in the pantry, without duplicates
        options = sorted(set(ingredient_options) | pantry)
        with st.popover("Edit pantry", icon=":material/edit:"):
            chosen = st.multiselect("Add or remove things", options, default=sorted(pantry),
                                    placeholder="Add sugar, flour, oil...")
            if set(chosen) != pantry:
                save_pantry(set(chosen))
                st.rerun()


# Tab 2: Cook

def record_meal(recipe, rescued_set, available_set):
    """Saves a cooked meal: adds the stamp, updates the history and removes
    the rescued food from the fridge.
    Returns True if the country is a new stamp.
    """
    data = st.session_state.data
    fridge = st.session_state.fridge

    passport = data.get("passport", [])
    history = data.get("history", [])

    is_new_stamp = stamp_passport(passport, recipe["area"])

    history.append({
        "recipe": recipe["name"],
        "area": recipe["area"],
        "rescued": sorted(rescued_set),
        "from_fridge": sorted(available_set),
        "thumb": recipe.get("thumb", ""),
    })

    for ing_name in rescued_set:
        fridge.remove(ing_name)

    data["passport"] = passport
    data["history"] = history
    save_fridge(fridge)
    return is_new_stamp


def show_ingredients_and_steps(recipe):
    """Shows the ingredient list with amounts and the numbered steps."""
    # Things from the fridge or the pantry are marked as "have"
    have = st.session_state.fridge.get_names() | get_pantry()
    measures = recipe.get("measures", {})

    st.markdown('<div class="sub-title">Ingredients</div>', unsafe_allow_html=True)
    lines_html = ""
    shown = []
    for name in recipe["ingredients"]:
        # Some recipes list an ingredient twice, we show it only once
        if name in shown:
            continue
        shown.append(name)
        # Ingredients you already have are shown in green with a check mark
        css_class = "ing-line have" if name in have else "ing-line"
        check = "✓ " if name in have else ""
        lines_html += (
            f'<div class="{css_class}"><span>{check}{name.capitalize()}</span>'
            f'<span class="amount">{measures.get(name, "")}</span></div>'
        )
    st.markdown(f'<div class="ing-list">{lines_html}</div>', unsafe_allow_html=True)

    st.markdown('<div class="sub-title">Steps</div>', unsafe_allow_html=True)
    steps = recipe.get("steps") or [recipe.get("instructions", "No instructions available.")]
    steps_html = ""
    for number, step in enumerate(steps, start=1):
        steps_html += (
            f'<div class="step"><span class="step-number">{number}</span>'
            f'<span>{step}</span></div>'
        )
    st.markdown(steps_html, unsafe_allow_html=True)


def show_shopping_qr(recipe, missing_set):
    """Shows the QR code on the left and the list with amounts on the right."""
    measures = recipe.get("measures", {})
    col_qr, col_list = st.columns([1, 1.3])
    with col_qr:
        qr_path = create_shopping_qr(sorted(missing_set), base_url=app_url_for_phone())
        st.image(qr_path, width="stretch")
    with col_list:
        st.markdown("**Scan with your phone** to take this list to the store.")
        items_html = ""
        for name in sorted(missing_set):
            items_html += (
                f'<div class="ing-line"><span>{name.capitalize()}</span>'
                f'<span class="amount">{measures.get(name, "")}</span></div>'
            )
        st.markdown(items_html, unsafe_allow_html=True)


def cooked_message_html(rescued_set, is_new, area):
    """Builds the little summary box that appears after cooking."""
    rows = ""
    if rescued_set:
        used = ", ".join([name.capitalize() for name in sorted(rescued_set)])
        rows += f'<div class="cooked-row"><span>Removed from your fridge</span><b>{used}</b></div>'
    if is_new:
        rows += (f'<div class="cooked-row"><span>New passport stamp</span>'
                 f'<b>{flag_for(area)} {area}</b></div>')
    return f'<div class="cooked-box"><div class="cooked-title">✓ Meal saved</div>{rows}</div>'


def show_recipe_card(recipe, rescued_set, available_set, missing_set, total_count):
    """Shows one recipe with its picture, ingredients, steps and buttons."""
    area = recipe["area"]
    flag = flag_for(area)

    # Picture on the left, information on the right.
    # On a phone Streamlit puts the columns below each other automatically.
    col_img, col_info = st.columns([1, 1], gap="medium")

    with col_img:
        if recipe.get("thumb"):
            st.markdown(f'<img class="recipe-hero" src="{recipe["thumb"]}">',
                        unsafe_allow_html=True)

    with col_info:
        st.markdown(
            f'<div class="recipe-title">{recipe["name"]}</div>'
            f'<div class="recipe-area">{flag} {area}</div>',
            unsafe_allow_html=True,
        )

        if rescued_set:
            st.markdown(
                f'<div class="info-box info-uses"><b>Uses up from your fridge</b>'
                f'{", ".join(sorted(rescued_set))}</div>',
                unsafe_allow_html=True,
            )

        if available_set:
            st.markdown(
                f'<div class="info-box info-have"><b>Also from your fridge</b>'
                f'{", ".join(sorted(available_set))}</div>',
                unsafe_allow_html=True,
            )

        from_pantry = set(recipe["ingredients"]) & get_pantry()
        if from_pantry:
            st.markdown(
                f'<div class="info-box info-pantry"><b>From your pantry</b>'
                f'{", ".join(sorted(from_pantry))}</div>',
                unsafe_allow_html=True,
            )

        if missing_set:
            st.markdown(
                f'<div class="info-box info-needs"><b>You still need</b>'
                f'{", ".join(sorted(missing_set))}</div>',
                unsafe_allow_html=True,
            )
            show_have_at_home(recipe, missing_set)
        else:
            st.markdown(
                '<div class="info-box info-uses"><b>Good news</b>'
                'You have everything you need.</div>',
                unsafe_allow_html=True,
            )

    with st.expander("Ingredients and steps"):
        show_ingredients_and_steps(recipe)

    if missing_set:
        word = "item" if len(missing_set) == 1 else "items"
        with st.expander(f"Shopping list ({len(missing_set)} {word})"):
            show_shopping_qr(recipe, missing_set)

    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        cooked = st.button("I cooked this!", type="primary", width="stretch")
    with col_btn2:
        if total_count > 1:
            if st.button("Show another", width="stretch"):
                st.session_state.recipe_index += 1
                st.rerun()

    if cooked:
        is_new = record_meal(recipe, rescued_set, available_set)
        # Remember the message and draw the page again, so the fridge and
        # the progress tab already show the change
        st.session_state.cooked_message = cooked_message_html(rescued_set, is_new, area)
        st.rerun()


def show_have_at_home(recipe, missing_set):
    """Lets the user tick missing things they already have at home.
    They go to the pantry, so they are not missing any more.
    """
    with st.popover("I have some of these", icon=":material/kitchen:", width="stretch"):
        chosen = st.pills("Tap what you have at home", sorted(missing_set),
                          selection_mode="multi", key=f"have_{recipe['id']}")
        if st.button("Add to my pantry", type="primary", width="stretch",
                     disabled=not chosen, key=f"pantry_btn_{recipe['id']}"):
            save_pantry(get_pantry() | set(chosen))
            # The order of the recipes changes now, so we remember
            # this recipe to show it again after the rerun
            st.session_state.keep_recipe = recipe["id"]
            st.rerun()


def result_bar_html(number, text, note):
    """Builds the bar above the recipe: big number, short text and a small note."""
    return (f'<div class="result-bar"><span><b>{number}</b>{text}</span>'
            f'<span class="result-note">{note}</span></div>')


def reset_recipe_index():
    """Starts again with the first recipe (used when another country is chosen)."""
    st.session_state.recipe_index = 0


def surprise_me(countries, labels, passport):
    """Chooses a random country you haven't cooked yet (or any, if all are done)."""
    country = pick_next_destination(countries, passport)
    if country is None:
        country = random.choice(countries)
    st.session_state.explore_country = labels[countries.index(country)]
    reset_recipe_index()


def show_cook_tab():
    """Shows the Cook tab: finds the recipes for Rescue or Explore and shows one."""
    fridge = st.session_state.fridge
    passport = st.session_state.data.get("passport", [])

    st.markdown('<div class="section-title">What shall we cook?</div>',
                unsafe_allow_html=True)

    # Message from the last "I cooked this!" (shown once)
    if "cooked_message" in st.session_state:
        st.markdown(st.session_state.cooked_message, unsafe_allow_html=True)
        del st.session_state.cooked_message

    mode = st.radio("mode", ["Rescue", "Explore"], horizontal=True,
                    label_visibility="collapsed")

    try:
        all_recipes = cached_all_recipes()
    except Exception:
        st.warning("Could not load the recipes. Check your internet connection.")
        return

    if mode == "Rescue":
        if len(fridge) == 0:
            st.info("Add ingredients to your fridge first to get recipe suggestions.")
            return

        # All recipes that use something from the fridge. The ones that
        # save "use now" and "use soon" food come first. take_turns mixes
        # them, so the next recipe uses a different ingredient.
        ranked = take_turns(rescue_suggestions(all_recipes, fridge, get_pantry()))
        if not ranked:
            st.info("No recipe uses your ingredients yet. Try adding more to your fridge.")
            return

        st.markdown(result_bar_html(len(ranked), "recipes use something from your fridge",
                                    "Saves food first"), unsafe_allow_html=True)
    else:
        # Only countries that really have recipes
        countries = countries_with_recipes(all_recipes)
        only_new = st.toggle("Only countries I haven't cooked yet")
        if only_new:
            countries = [c for c in countries if c not in passport]
            if not countries:
                st.success("You visited every country!")
                return

        labels = []
        for c in countries:
            label = f"{flag_for(c)} {c}"
            if c in passport:
                label += "  ✓"
            labels.append(label)

        col_search, col_random = st.columns([3, 1], vertical_alignment="bottom")
        with col_search:
            chosen_label = st.selectbox(
                "Which country do you feel like?", labels, index=None,
                placeholder="Type a country, e.g. Italy", key="explore_country",
                on_change=reset_recipe_index,
            )
        with col_random:
            st.button("Surprise me", width="stretch", on_click=surprise_me,
                      args=(countries, labels, passport))

        if chosen_label is None:
            st.caption(f"{len(countries)} countries to choose from. ✓ means you already cooked from there.")
            return

        chosen_country = countries[labels.index(chosen_label)]
        country_recipes = recipes_from_country(all_recipes, chosen_country)
        st.markdown(result_bar_html(len(country_recipes),
                                    f"dishes from {flag_for(chosen_country)} {chosen_country}",
                                    "Best match first"), unsafe_allow_html=True)

        ranked = rank_recipes(country_recipes, fridge, get_pantry())

    # After adding something to the pantry we stay on the same recipe
    if "keep_recipe" in st.session_state:
        for position, result in enumerate(ranked):
            if result[0]["id"] == st.session_state.keep_recipe:
                st.session_state.recipe_index = position
        del st.session_state.keep_recipe

    idx = st.session_state.recipe_index % len(ranked)
    recipe, rescued_set, available_set, missing_set = ranked[idx]

    show_recipe_card(recipe, rescued_set, available_set, missing_set, len(ranked))


# Tab 3: Progress

def show_progress_tab():
    """Shows the Progress tab: numbers, passport and recently cooked meals."""
    data = st.session_state.data
    fridge = st.session_state.fridge
    history = data.get("history", [])
    passport = data.get("passport", [])

    stats = compute_statistics(history, passport, fridge)

    try:
        all_areas = countries_with_recipes(cached_all_recipes())
    except Exception:
        all_areas = sorted(COUNTRY_FLAGS.keys())

    st.markdown('<div class="section-title">My progress</div>', unsafe_allow_html=True)

    # Metric cards
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(
            f'<div class="metric-card">'
            f'<div class="metric-value">{stats["recipes_cooked"]}</div>'
            f'<div class="metric-label">Meals cooked</div></div>',
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            f'<div class="metric-card">'
            f'<div class="metric-value">{stats["ingredients_rescued"]}</div>'
            f'<div class="metric-label">Ingredients saved</div></div>',
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            f'<div class="metric-card">'
            f'<div class="metric-value">{stats["countries_visited"]}</div>'
            f'<div class="metric-label">Countries</div></div>',
            unsafe_allow_html=True,
        )

    # Highlights
    fav_area = favorite_country(history)
    top_rescued = stats["top_rescued"]

    fav_display = f"{flag_for(fav_area)} {fav_area}" if fav_area else "Nothing yet"
    top_display = top_rescued.capitalize() if top_rescued else "Nothing yet"

    st.markdown('<div class="sub-title">Highlights</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="highlight-card">'
        f'<div class="highlight-row">'
        f'<span class="highlight-label">Favorite cuisine</span>'
        f'<span class="highlight-value">{fav_display}</span>'
        f'</div>'
        f'<div class="highlight-row">'
        f'<span class="highlight-label">Top rescued ingredient</span>'
        f'<span class="highlight-value">{top_display}</span>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # Culinary passport: only the stamps you collected
    st.markdown('<div class="sub-title">Culinary passport</div>', unsafe_allow_html=True)
    st.progress(len(passport) / max(len(all_areas), 1),
                text=f"{len(passport)} of {len(all_areas)} countries")

    if passport:
        cells_html = ""
        for area in passport:
            # How many meals from this country did we cook?
            times = sum(1 for meal in history if meal.get("area") == area)
            label = "1 meal" if times == 1 else f"{times} meals"
            cells_html += (
                f'<div class="passport-cell">'
                f'<span class="flag">{flag_for(area)}</span>{area}'
                f'<span class="times">{label}</span></div>'
            )
        st.markdown(f'<div class="passport-grid">{cells_html}</div>', unsafe_allow_html=True)
    else:
        st.caption("Cook your first recipe to get a stamp.")

    # Recently cooked
    st.markdown('<div class="sub-title">Recently cooked</div>', unsafe_allow_html=True)
    if not history:
        st.caption("Your first cooked meal will appear here.")
    else:
        # Older entries have no picture saved, so we look it up by name
        try:
            pictures = {r["name"]: r["thumb"] for r in cached_all_recipes()}
        except Exception:
            pictures = {}

        for meal in reversed(history[-5:]):
            name = meal.get("recipe", "Meal")
            area = meal.get("area", "Unknown")
            thumb = meal.get("thumb") or pictures.get(name, "")
            image_html = f'<img src="{thumb}">' if thumb else ""
            # Rescued food first, then other things from the fridge.
            # Older meals were saved without "from_fridge".
            chip_html = ""
            if meal.get("rescued"):
                chip_html += f'<span class="chip">Used up: {", ".join(meal["rescued"])}</span> '
            if meal.get("from_fridge"):
                chip_html += (f'<span class="chip chip-muted">From the fridge: '
                              f'{", ".join(meal["from_fridge"])}</span>')
            st.markdown(
                f'<div class="meal-card">{image_html}<div>'
                f'<div class="meal-name">{name}</div>'
                f'<div class="meal-meta">{flag_for(area)} {area}</div>'
                f'{chip_html}</div></div>',
                unsafe_allow_html=True,
            )


# Main layout

# Welcome banner. The first picture is the big one in the middle.
hero_pictures = ""
for name in ["avocado", "tomato", "lemon", "broccoli", "carrots", "basil"]:
    hero_pictures += f'<img src="{ingredient_image_url(name)}">'

st.markdown(
    '<div class="hero"><div>'
    '<div class="hero-brand">FridgeQuest</div>'
    '<div class="hero-title">Cook what you have,<br><span>before it\'s gone.</span></div>'
    '<div class="hero-chips"><span>Rescue food</span><span>63 countries</span>'
    '<span>Collect stamps</span></div>'
    f'</div><div class="hero-food">{hero_pictures}</div></div>',
    unsafe_allow_html=True,
)

tab_fridge, tab_cook, tab_progress = st.tabs(["Fridge", "Cook", "Progress"])

with tab_fridge:
    show_fridge_tab()

with tab_cook:
    show_cook_tab()

with tab_progress:
    show_progress_tab()
