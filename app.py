"""
FridgeQuest — Streamlit web app.

Streamlit re-runs this entire script from top to bottom on every user
interaction.  We store all data in st.session_state and cache API calls
with @st.cache_data to avoid reloading on every click.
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
from fridgequest.qr_export import create_shopping_qr, shopping_list_text, get_app_url

st.set_page_config(page_title="FridgeQuest", page_icon="🧊", layout="centered")


# ── Shopping list page (opened from the QR code on the phone) ───────────

def show_shopping_page(items):
    """Show only the shopping list with a copy button (st.code has one built in)."""
    st.title("🛒 Shopping list")
    st.caption("Tap the copy icon in the box and paste the list into your notes.")
    st.code(shopping_list_text(items), language=None)


def app_url_for_phone():
    """Return the address the phone should open.

    st.context.url is the address in the browser right now.
    Online (e.g. on Streamlit Cloud) we can use it directly.
    On "localhost" the phone can't reach it, so we use the
    computer's address in the Wi-Fi instead.
    """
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

# ── Custom CSS ──────────────────────────────────────────────────────────

st.markdown("""
<style>
    /* Header area */
    .main-header {
        color: #315B45;
        font-size: 1.8rem;
        font-weight: 700;
        margin-bottom: 0;
        letter-spacing: -0.5px;
    }
    .main-subtitle {
        color: #858C82;
        font-size: 0.95rem;
        margin-top: -4px;
        margin-bottom: 12px;
    }
    .green-divider {
        height: 2px;
        background: linear-gradient(90deg, #315B45 0%, #E8EFE7 100%);
        border: none;
        margin: 8px 0 20px 0;
        border-radius: 1px;
    }

    /* Section headers */
    .section-title {
        color: #315B45;
        font-size: 1.35rem;
        font-weight: 600;
        margin-top: 16px;
        margin-bottom: 2px;
    }
    .section-desc {
        color: #858C82;
        font-size: 0.9rem;
        margin-bottom: 16px;
    }

    /* Status group headers */
    .status-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 8px 0 4px 0;
        border-bottom: 1px solid #E8E9E3;
        margin-bottom: 4px;
    }
    .status-label {
        font-weight: 600;
        font-size: 0.95rem;
    }
    .status-count {
        color: #858C82;
        font-size: 0.85rem;
    }

    /* Ingredient rows */
    .ing-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 10px 14px;
        background: white;
        border: 1px solid #E8E9E3;
        border-radius: 10px;
        margin-bottom: 6px;
    }
    .ing-name {
        font-weight: 500;
        font-size: 0.95rem;
        color: #2B3A30;
    }

    /* Metric cards */
    .metric-card {
        background: white;
        border: 1px solid #E8E9E3;
        border-radius: 10px;
        padding: 18px 16px;
        text-align: left;
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: 700;
        color: #315B45;
        margin-bottom: 2px;
    }
    .metric-label {
        font-size: 0.85rem;
        color: #858C82;
    }

    /* Highlights card */
    .highlight-card {
        background: white;
        border: 1px solid #E8E9E3;
        border-radius: 10px;
        padding: 16px 20px;
        margin-bottom: 16px;
    }
    .highlight-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 10px 0;
    }
    .highlight-row + .highlight-row {
        border-top: 1px solid #E8E9E3;
    }
    .highlight-label {
        color: #858C82;
        font-size: 0.9rem;
    }
    .highlight-value {
        font-weight: 600;
        font-size: 0.95rem;
    }

    /* Passport grid */
    .passport-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 8px;
        margin-top: 8px;
    }
    .passport-cell {
        background: white;
        border: 1px solid #E8E9E3;
        border-radius: 10px;
        padding: 14px 8px;
        text-align: center;
        font-size: 0.85rem;
    }
    .passport-cell .flag {
        font-size: 1.1rem;
        display: block;
        margin-bottom: 4px;
    }
    .passport-visited {
        background: #E8EFE7;
        border-color: #C5D6C3;
    }

    /* Recipe card */
    .recipe-label {
        font-size: 0.75rem;
        color: #858C82;
        letter-spacing: 1px;
        text-transform: uppercase;
        margin-bottom: 4px;
    }
    .recipe-title {
        font-size: 1.3rem;
        font-weight: 700;
        color: #2B3A30;
        margin-bottom: 2px;
    }
    .recipe-area {
        font-size: 0.95rem;
        color: #858C82;
        margin-bottom: 12px;
    }

    /* Saves / Missing badges */
    .badge-saves {
        background: #E8EFE7;
        color: #315B45;
        padding: 8px 14px;
        border-radius: 8px;
        font-size: 0.9rem;
        margin-bottom: 6px;
    }
    .badge-missing {
        background: #FFF3E0;
        color: #A0522D;
        padding: 8px 14px;
        border-radius: 8px;
        font-size: 0.9rem;
        margin-bottom: 6px;
    }

    /* Footer */
    .app-footer {
        text-align: center;
        color: #858C82;
        font-size: 0.8rem;
        padding: 24px 0 8px 0;
        border-top: 1px solid #E8E9E3;
        margin-top: 32px;
    }

    /* Smaller button text */
    div.stButton > button {
        border-radius: 8px;
    }

    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0;
        background: #F0F1ED;
        border-radius: 10px;
        padding: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 8px 24px;
        font-weight: 500;
    }
    .stTabs [aria-selected="true"] {
        background: white;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    }
</style>
""", unsafe_allow_html=True)


# ── Session state initialisation ────────────────────────────────────────

if "data" not in st.session_state:
    st.session_state.data = load_data()

if "fridge" not in st.session_state:
    st.session_state.fridge = Fridge.from_list(
        st.session_state.data.get("fridge", [])
    )

if "recipe_index" not in st.session_state:
    st.session_state.recipe_index = 0


# ── Constants ───────────────────────────────────────────────────────────

STATUS_ICONS = {"fresh": "🟢", "soon": "🟡", "urgent": "🔴"}
STATUS_LABELS = {"urgent": "Use now", "soon": "Use soon", "fresh": "Fresh"}
STATUS_DOTS = {"urgent": "🔴", "soon": "🟡", "fresh": "🟢"}

AREA_FLAGS = {
    "Afghan": "🇦🇫", "Albanian": "🇦🇱", "Algerian": "🇩🇿", "American": "🇺🇸",
    "Andorran": "🇦🇩", "Angolan": "🇦🇴", "Antiguan, Barbudan": "🇦🇬", "Argentine": "🇦🇷",
    "Armenian": "🇦🇲", "Aruban": "🇦🇼", "Australian": "🇦🇺", "Austrian": "🇦🇹",
    "Azerbaijani": "🇦🇿", "Bahamian": "🇧🇸", "Bahraini": "🇧🇭", "Bangladeshi": "🇧🇩",
    "Barbadian": "🇧🇧", "Belarusian": "🇧🇾", "Belgian": "🇧🇪", "Belizean": "🇧🇿",
    "Beninese": "🇧🇯", "Bermudian": "🇧🇲", "Bhutanese": "🇧🇹", "Bolivian": "🇧🇴",
    "Bosnian, Herzegovinian": "🇧🇦", "Brazilian": "🇧🇷", "British": "🇬🇧", "Bruneian": "🇧🇳",
    "Bulgarian": "🇧🇬", "Burkinabe": "🇧🇫", "Burmese": "🇲🇲", "Burundian": "🇧🇮",
    "Cambodian": "🇰🇭", "Cameroonian": "🇨🇲", "Canadian": "🇨🇦", "Cape Verdian": "🇨🇻",
    "Caymanian": "🇰🇾", "Central African": "🇨🇫", "Chadian": "🇹🇩", "Channel Islander": "🇬🇬",
    "Chilean": "🇨🇱", "Chinese": "🇨🇳", "Colombian": "🇨🇴", "Congolese": "🇨🇬",
    "Costa Rican": "🇨🇷", "Croatian": "🇭🇷", "Cuban": "🇨🇺", "Cypriot": "🇨🇾",
    "Czech": "🇨🇿", "Danish": "🇩🇰", "Djibouti": "🇩🇯", "Dominican": "🇩🇴",
    "Dutch": "🇳🇱", "Ecuadorean": "🇪🇨", "Egyptian": "🇪🇬", "Emirati": "🇦🇪",
    "Equatorial Guinean": "🇬🇶", "Eritrean": "🇪🇷", "Estonian": "🇪🇪", "Ethiopian": "🇪🇹",
    "Faroese": "🇫🇴", "Fijian": "🇫🇯", "Filipino": "🇵🇭", "Finnish": "🇫🇮",
    "French": "🇫🇷", "Gabonese": "🇬🇦", "Gambian": "🇬🇲", "Georgian": "🇬🇪",
    "German": "🇩🇪", "Ghanaian": "🇬🇭", "Gibraltar": "🇬🇮", "Greek": "🇬🇷",
    "Greenlandic": "🇬🇱", "Grenadian": "🇬🇩", "Guadeloupian": "🇬🇵", "Guamanian": "🇬🇺",
    "Guatemalan": "🇬🇹", "Guinea-Bissauan": "🇬🇼", "Guinean": "🇬🇳", "Guyanese": "🇬🇾",
    "Haitian": "🇭🇹", "Honduran": "🇭🇳", "Hong Konger": "🇭🇰", "Hungarian": "🇭🇺",
    "Icelander": "🇮🇸", "Indian": "🇮🇳", "Indonesian": "🇮🇩", "Iranian": "🇮🇷",
    "Iraqi": "🇮🇶", "Irish": "🇮🇪", "Israeli": "🇮🇱", "Italian": "🇮🇹",
    "Ivorian": "🇨🇮", "Jamaican": "🇯🇲", "Japanese": "🇯🇵", "Jordanian": "🇯🇴",
    "Kazakhstani": "🇰🇿", "Kenyan": "🇰🇪", "Kirghiz": "🇰🇬", "Kosovar": "🇽🇰",
    "Kuwaiti": "🇰🇼", "Laotian": "🇱🇦", "Latvian": "🇱🇻", "Lebanese": "🇱🇧",
    "Liberian": "🇱🇷", "Libyan": "🇱🇾", "Liechtensteiner": "🇱🇮", "Lithuanian": "🇱🇹",
    "Luxembourger": "🇱🇺", "Macedonian": "🇲🇰", "Malagasy": "🇲🇬", "Malawian": "🇲🇼",
    "Malaysian": "🇲🇾", "Maldivan": "🇲🇻", "Malian": "🇲🇱", "Maltese": "🇲🇹",
    "Mauritian": "🇲🇺", "Mexican": "🇲🇽", "Moldovan": "🇲🇩", "Mongolian": "🇲🇳",
    "Montenegrin": "🇲🇪", "Moroccan": "🇲🇦", "Mosotho": "🇱🇸", "Motswana": "🇧🇼",
    "Mozambican": "🇲🇿", "Namibian": "🇳🇦", "Nepalese": "🇳🇵", "New Zealander": "🇳🇿",
    "Ni-Vanuatu": "🇻🇺", "Nicaraguan": "🇳🇮", "Nigerian": "🇳🇬", "Nigerien": "🇳🇪",
    "North Korean": "🇰🇵", "Norwegian": "🇳🇴", "Omani": "🇴🇲", "Pakistani": "🇵🇰",
    "Palestinian": "🇵🇸", "Panamanian": "🇵🇦", "Papua New Guinean": "🇵🇬", "Paraguayan": "🇵🇾",
    "Peruvian": "🇵🇪", "Polish": "🇵🇱", "Portuguese": "🇵🇹", "Puerto Rican": "🇵🇷",
    "Qatari": "🇶🇦", "Romanian": "🇷🇴", "Russian": "🇷🇺", "Rwandan": "🇷🇼",
    "Saint Lucian": "🇱🇨", "Salvadoran": "🇸🇻", "Sammarinese": "🇸🇲", "Samoan": "🇼🇸",
    "Saudi Arabian": "🇸🇦", "Senegalese": "🇸🇳", "Serbian": "🇷🇸", "Seychellois": "🇸🇨",
    "Sierra Leonean": "🇸🇱", "Singaporean": "🇸🇬", "Slovak": "🇸🇰", "Slovene": "🇸🇮",
    "Solomon Islander": "🇸🇧", "Somali": "🇸🇴", "South African": "🇿🇦", "South Korean": "🇰🇷",
    "South Sudanese": "🇸🇸", "Spanish": "🇪🇸", "Sri Lankan": "🇱🇰", "Sudanese": "🇸🇩",
    "Surinamer": "🇸🇷", "Swedish": "🇸🇪", "Swiss": "🇨🇭", "Syrian": "🇸🇾",
    "Tadzhik": "🇹🇯", "Taiwanese": "🇹🇼", "Tanzanian": "🇹🇿", "Thai": "🇹🇭",
    "Togolese": "🇹🇬", "Tongan": "🇹🇴", "Trinidadian": "🇹🇹", "Tunisian": "🇹🇳",
    "Turkish": "🇹🇷", "Turkmen": "🇹🇲", "Tuvaluan": "🇹🇻", "Ugandan": "🇺🇬",
    "Ukrainian": "🇺🇦", "Uruguayan": "🇺🇾", "Uzbekistani": "🇺🇿", "Venezuelan": "🇻🇪",
    "Vietnamese": "🇻🇳", "Yemeni": "🇾🇪", "Zambian": "🇿🇲", "Zimbabwean": "🇿🇼",
}

FALLBACK_INGREDIENTS = [
    "butter", "cheese", "chicken", "cream", "eggs", "flour", "garlic",
    "lemon", "milk", "onion", "pasta", "potatoes", "rice", "salmon",
    "spinach", "tomatoes",
]


def flag_for(area):
    return AREA_FLAGS.get(area, "🌍")


def save_fridge(fridge):
    data = st.session_state.data
    data["fridge"] = fridge.to_list()
    save_data(data)


# ── Cached API wrappers ─────────────────────────────────────────────────

@st.cache_data(show_spinner="Loading ingredients…")
def cached_ingredient_names():
    return list_ingredients()


@st.cache_data(show_spinner="Loading countries…")
def cached_areas():
    return list_areas()


@st.cache_data(show_spinner="Searching recipes…")
def cached_search_by_ingredient(name):
    return search_by_ingredient(name)


@st.cache_data(show_spinner="Searching recipes…")
def cached_search_by_area(area):
    return search_by_area(area)


@st.cache_data(show_spinner="Loading recipe details…")
def cached_recipe_details(meal_id):
    return get_recipe_details(meal_id)


def fetch_full_recipes(summary_list, limit=8):
    recipes = []
    for item in summary_list[:limit]:
        detail = cached_recipe_details(item["id"])
        if detail is not None:
            recipes.append(detail)
    return recipes


# ── Tab 1: Fridge ───────────────────────────────────────────────────────

def show_fridge_tab():
    fridge = st.session_state.fridge

    st.markdown('<div class="section-title">My fridge</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-desc">Keep track of your ingredients.</div>',
                unsafe_allow_html=True)

    try:
        ingredient_options = cached_ingredient_names()
    except Exception:
        ingredient_options = FALLBACK_INGREDIENTS
    if not ingredient_options:
        ingredient_options = FALLBACK_INGREDIENTS

    with st.container(border=True):
        chosen_name = st.selectbox("Ingredient", ingredient_options, label_visibility="collapsed",
                                   key="add_ingredient_name")
        col_s, col_b = st.columns([2, 1])
        with col_s:
            status_display = list(VALID_STATUSES)
            chosen_status = st.selectbox("Status", status_display, label_visibility="collapsed",
                                         key="add_ingredient_status",
                                         format_func=lambda s: s.capitalize())
        with col_b:
            if st.button("Add ingredient", width="stretch", type="primary"):
                new_item = Ingredient(chosen_name, chosen_status)
                if fridge.add(new_item):
                    save_fridge(fridge)
                    st.rerun()
                else:
                    st.warning(f"{chosen_name} is already in your fridge.")

    if len(fridge) == 0:
        st.info("Your fridge is empty. Add something to get started!")
        return

    for status in ("urgent", "soon", "fresh"):
        items = fridge.get_by_status(status)
        if not items:
            continue

        st.markdown(
            f'<div class="status-header">'
            f'<span class="status-label">{STATUS_DOTS[status]} {STATUS_LABELS[status]}</span>'
            f'<span class="status-count">{len(items)} item{"s" if len(items) != 1 else ""}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        for ing in items:
            col_name, col_status, col_del = st.columns([3, 1.5, 0.5])
            with col_name:
                st.markdown(f"**{ing.name.capitalize()}**")
            with col_status:
                current_idx = VALID_STATUSES.index(ing.status)
                new_status = st.selectbox(
                    "status", list(VALID_STATUSES), index=current_idx,
                    key=f"status_{ing.name}", label_visibility="collapsed",
                    format_func=lambda s: s.capitalize(),
                )
                if new_status != ing.status:
                    fridge.change_status(ing.name, new_status)
                    save_fridge(fridge)
                    st.rerun()
            with col_del:
                if st.button("✕", key=f"del_{ing.name}"):
                    fridge.remove(ing.name)
                    save_fridge(fridge)
                    st.rerun()


# ── Tab 2: Cook ─────────────────────────────────────────────────────────

def record_meal(recipe, rescued_set):
    data = st.session_state.data
    fridge = st.session_state.fridge

    passport = data.get("passport", [])
    history = data.get("history", [])

    is_new_stamp = stamp_passport(passport, recipe["area"])

    history.append({
        "recipe": recipe["name"],
        "area": recipe["area"],
        "rescued": sorted(rescued_set),
    })

    for ing_name in rescued_set:
        fridge.remove(ing_name)

    data["passport"] = passport
    data["history"] = history
    save_fridge(fridge)
    return is_new_stamp


def show_recipe_card(recipe, rescued_set, missing_set, total_count):
    area = recipe["area"]
    flag = flag_for(area)

    if recipe.get("thumb"):
        st.image(recipe["thumb"], width="stretch")

    st.markdown(
        f'<div class="recipe-label">BASED ON YOUR FRIDGE</div>'
        f'<div class="recipe-title">{recipe["name"]}</div>'
        f'<div class="recipe-area">{flag} {area} cuisine</div>',
        unsafe_allow_html=True,
    )

    if rescued_set:
        saved_text = ", ".join(sorted(rescued_set))
        st.markdown(
            f'<div class="badge-saves">♻️ <strong>Saves:</strong> {saved_text}</div>',
            unsafe_allow_html=True,
        )

    if missing_set:
        missing_text = ", ".join(sorted(missing_set))
        st.markdown(
            f'<div class="badge-missing">🛒 <strong>Missing:</strong> {missing_text}</div>',
            unsafe_allow_html=True,
        )
    elif rescued_set:
        st.markdown(
            '<div class="badge-saves">🛒 You have all ingredients!</div>',
            unsafe_allow_html=True,
        )

    with st.expander("Instructions"):
        st.write(recipe.get("instructions", "No instructions available."))

    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        if st.button("I cooked this!", type="primary", width="stretch"):
            is_new = record_meal(recipe, rescued_set)
            if is_new:
                st.balloons()
                st.success(f"New stamp: {flag} {area}!")
            else:
                st.success(f"Meal saved! ({flag} {area} already in passport)")
    with col_btn2:
        if total_count > 1:
            if st.button("Show another", width="stretch"):
                st.session_state.recipe_index = (
                    st.session_state.recipe_index + 1
                ) % total_count
                st.rerun()

    if missing_set:
        if st.button("Shopping list QR"):
            qr_path = create_shopping_qr(sorted(missing_set), base_url=app_url_for_phone())
            st.image(qr_path, caption="Scan with your phone to open the list", width=220)


def show_cook_tab():
    fridge = st.session_state.fridge
    passport = st.session_state.data.get("passport", [])

    st.markdown('<div class="section-title">What shall we cook?</div>',
                unsafe_allow_html=True)
    st.markdown('<div class="section-desc">Discover something delicious.</div>',
                unsafe_allow_html=True)

    mode = st.radio("mode", ["Rescue", "Explore"], horizontal=True,
                    label_visibility="collapsed")

    summaries = []

    if mode == "Rescue":
        target = fridge.get_most_urgent()
        if target is None:
            st.info("Add ingredients to your fridge first to get recipe suggestions.")
            return

        st.markdown(
            f"Searching recipes for **{target.name}** "
            f"({STATUS_ICONS[target.status]} {target.status})"
        )
        try:
            summaries = cached_search_by_ingredient(target.name)
        except Exception:
            st.warning("Could not reach the recipe service. Check your connection.")
            return
    else:
        try:
            all_areas = cached_areas()
        except Exception:
            st.warning("Could not reach the recipe service. Check your connection.")
            return

        unvisited = sorted([a for a in all_areas if a not in passport])
        if not unvisited:
            st.success("You visited every country!")
            return

        area_labels = [f"{flag_for(a)} {a}" for a in unvisited]
        chosen_label = st.selectbox("Pick a country to explore", area_labels)
        chosen_idx = area_labels.index(chosen_label)
        chosen_area = unvisited[chosen_idx]

        try:
            summaries = cached_search_by_area(chosen_area)
        except Exception:
            st.warning("Could not reach the recipe service. Check your connection.")
            return

    if not summaries:
        st.info("No recipes found, try another option.")
        return

    try:
        full_recipes = fetch_full_recipes(summaries)
    except Exception:
        st.warning("Could not reach the recipe service. Check your connection.")
        return

    if not full_recipes:
        st.info("No recipes found, try another option.")
        return

    ranked = rank_recipes(full_recipes, fridge)
    if not ranked:
        st.info("No recipes found, try another option.")
        return

    idx = st.session_state.recipe_index % len(ranked)
    recipe, rescued_set, _available_set, missing_set = ranked[idx]

    show_recipe_card(recipe, rescued_set, missing_set, len(ranked))


# ── Tab 3: Progress ────────────────────────────────────────────────────

def get_favorite_area(history):
    if not history:
        return None
    counts = {}
    for entry in history:
        area = entry.get("area")
        if area:
            counts[area] = counts.get(area, 0) + 1
    if not counts:
        return None
    return max(counts, key=counts.get)


def show_progress_tab():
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

    st.markdown('<div class="section-title">My progress</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-desc">Your journey towards less food waste.</div>',
        unsafe_allow_html=True,
    )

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

    st.markdown("")

    # Highlights
    fav_area = get_favorite_area(history)
    top_rescued = stats["top_rescued"]

    fav_display = f"{flag_for(fav_area)} {fav_area}" if fav_area else "—"
    top_display = f"🥕 {top_rescued.capitalize()}" if top_rescued else "—"

    st.markdown("**Highlights**")
    st.markdown(
        f'<div class="highlight-card">'
        f'<div class="highlight-row">'
        f'<span class="highlight-label">Favourite cuisine</span>'
        f'<span class="highlight-value">{fav_display}</span>'
        f'</div>'
        f'<div class="highlight-row">'
        f'<span class="highlight-label">Top rescued ingredient</span>'
        f'<span class="highlight-value">{top_display}</span>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # Culinary passport
    st.markdown("**Culinary passport**")
    st.markdown(
        '<div class="section-desc">Discover cuisines from around the world.</div>',
        unsafe_allow_html=True,
    )

    sorted_areas = sorted(all_areas)

    cells_html = ""
    for area in sorted_areas:
        if area in passport:
            cells_html += (
                f'<div class="passport-cell passport-visited">'
                f'<span class="flag">{flag_for(area)}</span>{area}</div>'
            )
        else:
            cells_html += (
                f'<div class="passport-cell">'
                f'<span class="flag">⬜</span>{area}</div>'
            )

    st.markdown(
        f'<div class="passport-grid">{cells_html}</div>',
        unsafe_allow_html=True,
    )

    st.markdown("")

    # Recently cooked
    st.markdown("**Recently cooked**")
    if not history:
        st.caption("Your first cooked meal will appear here.")
    else:
        recent_meals = list(reversed(history[-5:]))
        for meal in recent_meals:
            area = meal.get("area", "Unknown")
            rescued_list = meal.get("rescued", [])
            rescued_part = ""
            if rescued_list:
                rescued_part = f" — rescued: {', '.join(rescued_list)}"
            st.markdown(
                f"- **{meal.get('recipe', 'Meal')}** "
                f"({flag_for(area)} {area}){rescued_part}"
            )


# ── Main layout ─────────────────────────────────────────────────────────

st.markdown('<div class="main-header">FridgeQuest</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="main-subtitle">Make the most of what you have.</div>',
    unsafe_allow_html=True,
)
st.markdown('<div class="green-divider"></div>', unsafe_allow_html=True)

tab_fridge, tab_cook, tab_progress = st.tabs(["Fridge", "Cook", "Progress"])

with tab_fridge:
    show_fridge_tab()

with tab_cook:
    show_cook_tab()

with tab_progress:
    show_progress_tab()

st.markdown(
    '<div class="app-footer">FridgeQuest · Good food deserves another chance.</div>',
    unsafe_allow_html=True,
)
