# FridgeQuest

FridgeQuest is a small Python app that helps you cook with the food in your fridge before it goes bad. You add what you have, mark how urgent it is, and the app suggests recipes that use it. Every country you cook from gets a stamp in your culinary passport.

**Try it online: [fridgequest.streamlit.app](https://fridgequest.streamlit.app)**

> **If the app is sleeping:** the free Streamlit Cloud puts apps to sleep when nobody uses them for a while. If you see the message *"This app has gone to sleep due to inactivity"*:
> 1. Click the button **"Yes, get this app back up!"**
> 2. Wait about one minute while the app starts again.
> 3. The app opens by itself. The first time, loading the recipes can take a few more seconds.
>
> Online, every visitor has their own fridge for as long as the page is open. Reloading the page starts again with the example fridge.

All recipes come from the free [TheMealDB API](https://www.themealdb.com/api.php) (about 790 recipes from 60+ countries).

This project was made for the course Programmierung (PRO) at FH Technikum Wien.

## Features

### My Fridge
- Add ingredients from a list of all TheMealDB ingredients.
- Give each one a status: *Fresh*, *Use soon* or *Use now*.
- Change the status or delete an item directly on its card.
- Keep things like sugar, flour or oil in *My pantry*. They never end up on the shopping list.

### Cook
- **Rescue:** searches all recipes and shows the ones that use the most *Use now* and *Use soon* items first. With *Show another* you can go through the other matches.
- **Explore:** pick a country from the list or press *Surprise me* to get a country you have not cooked from yet.
- Every recipe shows the picture, what it rescues, what you already have, what you still need, the amounts and the steps.
- Basic things like water, salt and pepper never count as missing.
- *I cooked this!* removes the rescued items from the fridge, saves the meal and stamps your passport.

### Shopping list QR code
If a recipe needs things you don't have, the app makes a QR code. Scan it with your phone and a simple shopping list page opens, where you can copy the list into your notes.
The phone has to be in the same Wi-Fi as the computer (some public Wi-Fis block this), or you use the [online version](https://fridgequest.streamlit.app).

### Progress
- Meals cooked, ingredients rescued and countries visited.
- Favorite cuisine and most rescued ingredient.
- Culinary passport with all your stamps and recently cooked meals.

## How to use it

The easiest way is the online version. You don't have to install anything:

**[fridgequest.streamlit.app](https://fridgequest.streamlit.app)**

## Alternative: install it on your computer

You only need this if you want to run the code yourself, try the terminal version or keep your data saved. You need Python 3.10 or newer.

1. Download the project from GitHub and open a terminal in its folder.
2. Create a virtual environment and install the packages:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

3. Start the web app and open http://localhost:8501 in your browser:

```bash
streamlit run app.py
```

Or start the terminal version with a numbered menu:

```bash
python main.py
```

On your computer, the fridge, pantry, passport and cooked meals are saved in `data/fridgequest.json`.

## Tests

```bash
python -m unittest discover tests
```

All recipes in the app are real and come from TheMealDB. Only the tests use a few small example recipes written by hand. This way we know exactly which result is correct, and the tests also run without internet.

## Project structure

```text
fridgequest/
├── app.py                  # Streamlit web app
├── style.css               # Colors and layout of the web app
├── main.py                 # Terminal version
├── fridgequest/
│   ├── models.py           # Classes Ingredient and Fridge
│   ├── api.py              # Requests to TheMealDB
│   ├── logic.py            # Rescue, passport and statistics
│   ├── storage.py          # Load and save the JSON file
│   └── qr_export.py        # Shopping list and QR code
├── tests/                  # unittest for every module
├── notebooks/              # Step by step examples for each part
├── data/
│   └── fridgequest.json    # Saved user data
├── .streamlit/config.toml  # Theme and font for Streamlit
├── requirements.txt
└── pyproject.toml
```

## How it works

1. `api.get_all_recipes()` loads every recipe by asking TheMealDB for each letter from a to z.
2. `logic.compute_rescue()` compares the recipe with the fridge using sets:
   - **rescued** = recipe ingredients that are *Use now* or *Use soon*
   - **available** = other things from the fridge the recipe uses
   - **missing** = what you still have to buy
3. `logic.rank_recipes()` sorts the recipes: most rescued first, then fewest missing.
