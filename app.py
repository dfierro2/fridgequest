"""
FridgeQuest web app. Start with: streamlit run app.py

Streamlit runs this whole file again after every click. That is why we
keep our data in st.session_state and use @st.cache_data, so the
recipes are only downloaded once.
"""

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


# Shopping list page (opened from the QR code on the phone)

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

# Custom CSS

st.markdown("""
<style>
    /* Tabs: one big rounded bar, the active tab is filled green */
    .stTabs [role="tablist"] {
        display: flex;
        gap: 4px;
        background: #EEF1EC;
        border-radius: 14px;
        padding: 5px;
        border: none;
    }
    .stTabs [role="tab"] {
        flex: 1;
        justify-content: center;
        border-radius: 10px;
        padding: 10px 0;
        color: #5A6658;
        border: none;
    }
    .stTabs [role="tab"] p {
        font-size: 1rem;
        font-weight: 600;
    }
    .stTabs [role="tab"][aria-selected="true"] {
        background: #315B45;
        color: white;
    }
    .stTabs [role="tab"][aria-selected="true"] p {
        color: white;
    }
    /* Hide Streamlit's thin underline below the tabs */
    .stTabs [role="tablist"]::after,
    .stTabs .react-aria-SelectionIndicator {
        display: none;
    }

    /* Section titles */
    .section-title {
        color: #22302A;
        font-size: 1.5rem;
        font-weight: 700;
        letter-spacing: -0.5px;
        margin: 18px 0 12px 0;
    }
    .sub-title {
        color: #22302A;
        font-size: 1.1rem;
        font-weight: 700;
        margin: 24px 0 8px 0;
    }

    /* Fridge: one small overview with a bar split in three colours:
       terracotta = use now, ochre = use soon, sage green = fresh */
    .overview {
        margin: 18px 0 6px 0;
    }
    .overview-bar {
        display: flex;
        gap: 3px;
        height: 10px;
        border-radius: 999px;
        overflow: hidden;
        background: #F1EDE4;
    }
    .overview-bar .urgent { background: #B5573B; }
    .overview-bar .soon   { background: #B9892F; }
    .overview-bar .fresh  { background: #5E8C6A; }
    .overview-legend {
        display: flex;
        gap: 22px;
        margin-top: 10px;
        font-size: 0.88rem;
        color: #6F786C;
    }
    .overview-legend b {
        font-size: 1.05rem;
        color: #22302A;
        margin-right: 3px;
    }
    .dot {
        display: inline-block;
        width: 9px;
        height: 9px;
        border-radius: 50%;
        margin-right: 6px;
    }
    .dot-urgent { background: #B5573B; }
    .dot-soon   { background: #B9892F; }
    .dot-fresh  { background: #5E8C6A; }


    /* Welcome banner: warm cream card with ingredients "flying" on the right */
    .hero {
        position: relative;
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: #F4EEE3;
        border-radius: 28px;
        padding: 24px 30px;
        margin-bottom: 18px;
        overflow: hidden;
        min-height: 160px;
    }
    .hero-brand {
        font-size: 0.85rem;
        font-weight: 700;
        color: #315B45;
        letter-spacing: 0.3px;
    }
    .hero-title {
        font-size: 1.9rem;
        font-weight: 800;
        letter-spacing: -1px;
        line-height: 1.12;
        color: #22302A;
        margin: 8px 0 14px 0;
    }
    /* Marker effect under the second line */
    .hero-title span {
        color: #315B45;
        background: linear-gradient(transparent 62%, #F6D58A 62%);
    }
    .hero-chips span {
        display: inline-block;
        background: white;
        border-radius: 999px;
        padding: 5px 12px;
        margin: 0 6px 6px 0;
        font-size: 0.8rem;
        font-weight: 600;
        color: #4A5A4F;
    }
    .hero-food {
        position: relative;
        width: 210px;
        height: 160px;
        transform: scale(0.9);
        flex-shrink: 0;
    }
    /* Big soft green circle behind the food */
    .hero-food::before {
        content: "";
        position: absolute;
        left: 20px;
        top: 5px;
        width: 165px;
        height: 165px;
        border-radius: 50%;
        background: #DCE7DA;
    }
    .hero-food img {
        position: absolute;
        filter: drop-shadow(0 6px 8px rgba(0, 0, 0, 0.18));
    }
    .hero-food img:nth-child(1) { width: 92px; left: 60px;  top: 40px; }
    .hero-food img:nth-child(2) { width: 62px; left: 5px;   top: 20px;  transform: rotate(-18deg); }
    .hero-food img:nth-child(3) { width: 58px; left: 140px; top: 10px;  transform: rotate(20deg); }
    .hero-food img:nth-child(4) { width: 54px; left: 150px; top: 100px; transform: rotate(-10deg); }
    .hero-food img:nth-child(5) { width: 50px; left: 15px;  top: 110px; transform: rotate(14deg); }
    .hero-food img:nth-child(6) { width: 40px; left: 100px; top: 0;     transform: rotate(30deg); }
    /* On small screens there is no space for the pictures */
    @media (max-width: 640px) {
        .hero-food { display: none; }
        .hero-title { font-size: 1.7rem; }
    }

    /* Section titles with a small text below */
    .section-text {
        color: #6F786C;
        font-size: 0.95rem;
        margin: -8px 0 14px 0;
    }

    /* Fridge: picture of the ingredient in a soft square */
    .ing-thumb {
        width: 44px;
        height: 44px;
        object-fit: contain !important;
        background: #F3F5F1;
        border-radius: 14px;
        padding: 6px;
    }
    .ing-name {
        font-weight: 700;
        font-size: 1.02rem;
        color: #22302A;
        line-height: 1.2;
    }

    /* Fridge: if there is no picture we show the first letter instead */
    .ing-thumb-letter {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 44px;
        height: 44px;
        border-radius: 14px;
        background: #DCE7DA;
        color: #315B45;
        font-size: 1.4rem;
        font-weight: 800;
    }

    /* Recipe card: things from the pantry */
    .info-pantry {
        background: #F4EEE3;
        color: #5E5240;
    }

    /* Pantry: a cream card like the banner on top */
    .st-key-pantry-box {
        background: #F4EEE3;
        border: none !important;
        border-radius: 20px;
        padding: 20px 22px !important;
        margin-top: 22px;
    }
    .pantry-title {
        font-size: 1.15rem;
        font-weight: 800;
        color: #22302A;
    }
    .pantry-text {
        font-size: 0.88rem;
        color: #6F6656;
        margin: 2px 0 12px 0;
    }
    .pantry-chips {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-bottom: 6px;
    }
    .pantry-chip {
        display: flex;
        align-items: center;
        gap: 6px;
        background: white;
        border-radius: 999px;
        padding: 4px 12px 4px 4px;
        font-size: 0.88rem;
        font-weight: 600;
        color: #22302A;
    }
    .pantry-chip img, .pantry-chip .letter {
        width: 28px;
        height: 28px;
        border-radius: 50%;
        object-fit: contain;
        background: #F3F5F1;
    }
    .pantry-chip .letter {
        display: flex;
        align-items: center;
        justify-content: center;
        background: #DCE7DA;
        color: #315B45;
        font-weight: 800;
        font-size: 0.8rem;
    }
    .st-key-pantry-box button {
        background: white;
        border: none;
    }

    /* Fridge: "Cook these first" with one small tile per ingredient */
    .tip-box {
        margin: 26px 0 6px 0;
    }
    .tip-head {
        display: flex;
        align-items: baseline;
        justify-content: space-between;
        gap: 10px;
        flex-wrap: wrap;
        margin-bottom: 10px;
    }
    .tip-title {
        font-size: 1.1rem;
        font-weight: 800;
        color: #22302A;
    }
    .tip-text {
        font-size: 0.85rem;
        color: #6F786C;
    }
    .tip-tiles {
        display: flex;
        gap: 10px;
        overflow-x: auto;
    }
    .tip-tile {
        flex: 0 0 108px;
        background: #F4EEE3;
        border-radius: 16px;
        padding: 12px 8px 10px 8px;
        text-align: center;
    }
    .tip-tile img, .tip-tile .letter {
        width: 52px;
        height: 52px;
        object-fit: contain !important;
        margin: 0 auto 8px auto;
        display: block;
        filter: drop-shadow(0 4px 6px rgba(0, 0, 0, 0.12));
    }
    .tip-tile .letter {
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: 50%;
        background: #DCE7DA;
        color: #315B45;
        font-size: 1.5rem;
        font-weight: 800;
        filter: none;
    }
    .tip-name {
        font-size: 0.88rem;
        font-weight: 700;
        color: #22302A;
        line-height: 1.2;
    }
    .tip-status {
        display: inline-block;
        margin-top: 6px;
        border-radius: 999px;
        padding: 2px 9px;
        font-size: 0.72rem;
        font-weight: 700;
        color: white;
    }
    .tip-status-urgent { background: #B5573B; }
    .tip-status-soon   { background: #B9892F; }

    /* Cook: how many recipes were found */
    .result-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        flex-wrap: wrap;
        background: #F4EEE3;
        border-radius: 14px;
        padding: 10px 16px;
        margin: 4px 0 16px 0;
        color: #4A4033;
        font-size: 0.92rem;
    }
    .result-bar b {
        font-size: 1.3rem;
        font-weight: 800;
        color: #315B45;
        margin-right: 4px;
    }
    .result-note {
        background: white;
        border-radius: 999px;
        padding: 3px 12px;
        font-size: 0.78rem;
        font-weight: 600;
        color: #6F6656;
    }

    /* Fridge: empty state */
    .empty-box {
        text-align: center;
        background: white;
        border: 2px dashed #D5DDD3;
        border-radius: 20px;
        padding: 30px 20px;
        color: #6F786C;
    }
    .empty-box .big {
        font-size: 2.6rem;
    }
    .empty-box b {
        display: block;
        color: #22302A;
        font-size: 1.1rem;
        margin: 6px 0 4px 0;
    }

    /* Fridge: the selected status button gets the colour of the card */
    [class*="st-key-fridge-"] button[aria-checked="true"] p { font-weight: 700; }
    [class*="st-key-fridge-urgent"] button[aria-checked="true"] {
        background: #F6E6DE !important; border-color: #B5573B !important; color: #B5573B !important;
    }
    [class*="st-key-fridge-soon"] button[aria-checked="true"] {
        background: #F5ECD9 !important; border-color: #B9892F !important; color: #94701F !important;
    }
    [class*="st-key-fridge-fresh"] button[aria-checked="true"] {
        background: #E4ECE3 !important; border-color: #5E8C6A !important; color: #3F6B4C !important;
    }


    /* Fridge: group titles */
    .status-header {
        font-weight: 700;
        font-size: 0.95rem;
        color: #6F786C;
        margin: 18px 0 6px 0;
    }

    /* Fridge: every ingredient card gets a coloured border on the left */
    [class*="st-key-fridge-"] {
        background: white;
        gap: 0;
    }
    /* Streamlit puts a negative margin under every text block. In the
       cards this pushed the picture down, so we remove it there. */
    [class*="st-key-fridge-"] [data-testid="stMarkdownContainer"] {
        margin-bottom: 0 !important;
    }
    [class*="st-key-fridge-urgent"] { border-left: 5px solid #B5573B !important; }
    [class*="st-key-fridge-soon"]   { border-left: 5px solid #B9892F !important; }
    [class*="st-key-fridge-fresh"]  { border-left: 5px solid #5E8C6A !important; }

    /* Rounded pictures, like in food apps */
    [data-testid="stImage"] img {
        border-radius: 18px;
    }

    /* Recipe picture: the API pictures are square, so we show them square
       and nothing gets cut off */
    .recipe-hero {
        width: 100%;
        height: auto;
        aspect-ratio: 1 / 1;
        object-fit: cover !important;   /* Streamlit sets "scale-down" */
        border-radius: 18px;
        margin-bottom: 14px;
    }

    /* Recipe card */
    .recipe-title {
        font-size: 1.7rem;
        font-weight: 800;
        line-height: 1.2;
        letter-spacing: -0.5px;
        color: #22302A;
        margin: 0 0 4px 0;
    }
    .recipe-area {
        font-size: 1rem;
        color: #6F786C;
        margin-bottom: 14px;
    }
    .info-box {
        border-radius: 12px;
        padding: 12px 16px;
        font-size: 0.95rem;
        margin-bottom: 8px;
    }
    .info-box b {
        display: block;
        font-size: 0.8rem;
        margin-bottom: 2px;
    }
    .info-uses {
        background: #E8EFE7;
        color: #2B4A39;
    }
    .info-have {
        background: white;
        border: 1px solid #E6E8E1;
        color: #22302A;
    }
    .info-needs {
        background: #F6E6DE;
        color: #8E4630;
    }

    /* Progress: number cards */
    .metric-card {
        background: white;
        border: 1px solid #E6E8E1;
        border-radius: 16px;
        padding: 18px 16px;
    }
    .metric-value {
        font-size: 2rem;
        font-weight: 800;
        color: #315B45;
    }
    .metric-label {
        font-size: 0.85rem;
        color: #6F786C;
    }

    /* Progress: highlights */
    .highlight-card {
        background: white;
        border: 1px solid #E6E8E1;
        border-radius: 16px;
        padding: 6px 20px;
    }
    .highlight-row {
        display: flex;
        justify-content: space-between;
        padding: 12px 0;
    }
    .highlight-row + .highlight-row {
        border-top: 1px solid #E6E8E1;
    }
    .highlight-label {
        color: #6F786C;
    }
    .highlight-value {
        font-weight: 700;
    }

    /* Progress: passport stamps */
    .passport-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 8px;
    }
    .passport-cell {
        background: white;
        border: 1px solid #E6E8E1;
        border-radius: 16px;
        padding: 16px 8px 12px 8px;
        text-align: center;
        font-size: 0.9rem;
        font-weight: 700;
    }
    .passport-cell .flag {
        font-size: 2.2rem;
        display: block;
        line-height: 1;
        margin-bottom: 8px;
    }
    .passport-cell .times {
        display: block;
        color: #6F786C;
        font-size: 0.75rem;
        font-weight: 500;
        margin-top: 2px;
    }

    /* Ingredient list with amounts */
    .ing-list {
        margin: 4px 0 16px 0;
    }
    .ing-line {
        display: flex;
        justify-content: space-between;
        padding: 8px 0;
        border-bottom: 1px solid #EEF0EA;
    }
    .ing-line .amount {
        color: #6F786C;
    }
    .ing-line.have {
        color: #315B45;
        font-weight: 600;
    }

    /* Numbered cooking steps */
    .step {
        display: flex;
        gap: 14px;
        margin-bottom: 14px;
        line-height: 1.55;
    }
    .step-number {
        flex-shrink: 0;
        width: 28px;
        height: 28px;
        border-radius: 50%;
        background: #315B45;
        color: white;
        font-weight: 700;
        font-size: 0.85rem;
        display: flex;
        align-items: center;
        justify-content: center;
    }

    /* Message after cooking */
    .cooked-box {
        background: white;
        border: 1px solid #C9DAC6;
        border-left: 5px solid #315B45;
        border-radius: 14px;
        padding: 14px 18px;
        margin: 8px 0;
    }
    .cooked-title {
        font-weight: 800;
        font-size: 1.05rem;
        color: #315B45;
        margin-bottom: 6px;
    }
    .cooked-row {
        display: flex;
        justify-content: space-between;
        padding: 6px 0;
        border-top: 1px solid #EEF0EA;
    }
    .cooked-row span {
        color: #6F786C;
    }

    /* Recently cooked cards */
    .meal-card {
        display: flex;
        gap: 14px;
        align-items: center;
        background: white;
        border: 1px solid #E6E8E1;
        border-radius: 16px;
        padding: 10px;
        margin-bottom: 10px;
    }
    .meal-card img {
        width: 72px;
        height: 72px;
        border-radius: 12px;
        object-fit: cover !important;
    }
    .meal-name {
        font-weight: 700;
        line-height: 1.3;
    }
    .meal-meta {
        color: #6F786C;
        font-size: 0.85rem;
        margin-top: 2px;
    }
    .chip-muted {
        background: #F1EDE4 !important;
        color: #6F6656 !important;
    }
    .chip {
        display: inline-block;
        background: #E8EFE7;
        color: #315B45;
        border-radius: 999px;
        padding: 2px 10px;
        font-size: 0.8rem;
        font-weight: 600;
        margin-top: 6px;
    }

    /* Buttons */
    div.stButton > button {
        border-radius: 12px;
        font-weight: 600;
        padding: 10px 16px;
    }
</style>
""", unsafe_allow_html=True)


# Session state initialisation

if "data" not in st.session_state:
    st.session_state.data = load_data()

if "fridge" not in st.session_state:
    st.session_state.fridge = Fridge.from_list(
        st.session_state.data.get("fridge", [])
    )

if "recipe_index" not in st.session_state:
    st.session_state.recipe_index = 0


# Constants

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
    return COUNTRY_FLAGS.get(area, "🌍")


def running_online():
    """True on Streamlit Cloud, False on my own computer."""
    url = st.context.url or ""
    return "localhost" not in url and "127.0.0.1" not in url


def save_all():
    """Save the data in the JSON file, but only on my own computer.

    Online every visitor keeps their data only in st.session_state,
    so people don't overwrite each other's fridge.
    """
    if not running_online():
        save_data(st.session_state.data)


def save_fridge(fridge):
    data = st.session_state.data
    data["fridge"] = fridge.to_list()
    save_all()


# Cached API wrappers

@st.cache_data(show_spinner="Loading ingredients…")
def cached_ingredient_names():
    return list_ingredients()


@st.cache_data(show_spinner="Loading all recipes (only the first time)…")
def cached_all_recipes():
    return get_all_recipes()


@st.cache_data(show_spinner=False)
def cached_has_picture(name):
    return ingredient_has_picture(name)


def ingredient_thumb_html(name):
    """The picture of the ingredient, or its first letter if there is none."""
    if cached_has_picture(name):
        return f'<img class="ing-thumb" src="{ingredient_image_url(name)}">'
    return f'<div class="ing-thumb-letter">{name[0].upper()}</div>'


def get_pantry():
    """Things you have at home outside the fridge (sugar, flour, oil...)."""
    return set(st.session_state.data.get("pantry", []))


def save_pantry(pantry):
    data = st.session_state.data
    data["pantry"] = sorted(pantry)
    save_all()


# Tab 1: Fridge

def show_fridge_tab():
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
                                       placeholder="Search an ingredient…",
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
            if cached_has_picture(ing.name):
                picture = f'<img src="{ingredient_image_url(ing.name)}">'
            else:
                picture = f'<span class="letter">{ing.name[0].upper()}</span>'
            tiles += (
                f'<div class="tip-tile">{picture}'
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
            # The key gives the card a CSS class, so it gets a coloured border
            card_key = f"fridge-{status}-{ing.name.replace(' ', '_')}"
            with st.container(border=True, key=card_key):
                col_img, col_name, col_status, col_del = st.columns(
                    [0.55, 1.6, 2.6, 0.45], vertical_alignment="center")
                with col_img:
                    st.markdown(ingredient_thumb_html(ing.name), unsafe_allow_html=True)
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
    """A small round chip with the picture (or first letter) and the name."""
    if cached_has_picture(name):
        picture = f'<img src="{ingredient_image_url(name)}">'
    else:
        picture = f'<span class="letter">{name[0].upper()}</span>'
    return f'<span class="pantry-chip">{picture}{name.capitalize()}</span>'


def overview_html(fridge):
    """One bar split in three colours and the numbers below it.
    Every part of the bar is as wide as its share of the fridge."""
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
    """Things like sugar or flour: you have them, but not in the fridge.
    They never go on the shopping list."""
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
                                    placeholder="Add sugar, flour, oil…")
            if set(chosen) != pantry:
                save_pantry(set(chosen))
                st.rerun()


# Tab 2: Cook

def record_meal(recipe, rescued_set, available_set):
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
    """Show the ingredient list with amounts and the numbered steps."""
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
    """QR code on the left, the list with amounts on the right."""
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
    """Build the little summary box that appears after cooking."""
    rows = ""
    if rescued_set:
        used = ", ".join([name.capitalize() for name in sorted(rescued_set)])
        rows += f'<div class="cooked-row"><span>Removed from your fridge</span><b>{used}</b></div>'
    if is_new:
        rows += (f'<div class="cooked-row"><span>New passport stamp</span>'
                 f'<b>{flag_for(area)} {area}</b></div>')
    return f'<div class="cooked-box"><div class="cooked-title">✓ Meal saved</div>{rows}</div>'


def show_recipe_card(recipe, rescued_set, available_set, missing_set, total_count):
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
    """Let the user tick missing things they already have at home.
    They go to the pantry, so they are not missing any more."""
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
    """Bar above the recipe: big number, short text and a small note."""
    return (f'<div class="result-bar"><span><b>{number}</b>{text}</span>'
            f'<span class="result-note">{note}</span></div>')


def reset_recipe_index():
    """Start again with the first recipe (e.g. when another country is chosen)."""
    st.session_state.recipe_index = 0


def surprise_me(countries, labels, passport):
    """Choose a random country you haven't cooked yet (or any, if all are done)."""
    country = pick_next_destination(countries, passport)
    if country is None:
        country = random.choice(countries)
    st.session_state.explore_country = labels[countries.index(country)]
    reset_recipe_index()


def show_cook_tab():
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

    if mode == "Rescue":
        if len(fridge) == 0:
            st.info("Add ingredients to your fridge first to get recipe suggestions.")
            return

        try:
            all_recipes = cached_all_recipes()
        except Exception:
            st.warning("Could not reach the recipe service. Check your connection.")
            return

        # Every recipe that uses at least one thing from the fridge,
        # the ones that save "use now" / "use soon" items come first
        # take_turns: the next recipe rescues something else
        ranked = take_turns(rescue_suggestions(all_recipes, fridge, get_pantry()))
        if not ranked:
            st.info("No recipe uses your ingredients yet. Try adding more to your fridge.")
            return

        st.markdown(result_bar_html(len(ranked), "recipes use something from your fridge",
                                    "Saves food first"), unsafe_allow_html=True)
    else:
        try:
            all_recipes = cached_all_recipes()
        except Exception:
            st.warning("Could not reach the recipe service. Check your connection.")
            return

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

        # These recipes already have all details, so we can rank them directly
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
