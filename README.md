# FridgeQuest

FridgeQuest is a Python web app that helps you use food in your fridge before it goes bad and discover recipes from around the world. Recipes come from the free [TheMealDB API](https://www.themealdb.com/api.php).

![Screenshot placeholder](docs/screenshot.png)

# Features

- **🧊 Virtual Fridge**: Add ingredients with a freshness status (`🟢 fresh`, `🟡 soon`, or `🔴 urgent`), update their status, or remove them.
- **♻️ Rescue Mode**: Suggests recipes that save your most urgent ingredients first, ranked by how many at-risk items they rescue.
- **🌍 Explore Mode**: Pick a country you have not cooked from yet and discover new dishes.
- **🛂 Culinary Passport**: Earn a country stamp every time you cook a dish from a new cuisine.
- **🛒 Shopping List QR Code**: Generate a QR code for missing ingredients so you can scan it on your phone before going to the store.
- **📊 My Progress**: Track meals cooked, ingredients rescued, favorite cuisine, most rescued ingredient, and your last 5 cooked meals.

## Installation

1. Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

2. Install the dependencies and the package in editable mode:

```bash
pip install -r requirements.txt
pip install -e .
```

## How to Run

Start the Streamlit web app:

```bash
streamlit run app.py
```

You can also run the terminal version:

```bash
python main.py
```

## How to Run Tests

Run the unit test suite with `unittest`:

```bash
python -m unittest discover tests
```

## Project Structure

```text
fridgequest/
├── app.py                 # Streamlit web interface
├── main.py                # Terminal interface
├── fridgequest/
│   ├── __init__.py
│   ├── models.py          # Ingredient and Fridge classes
│   ├── api.py             # TheMealDB API calls (requests)
│   ├── logic.py           # Recipe ranking, passport, and stats calculations
│   ├── storage.py         # Load and save user data as JSON
│   └── qr_export.py       # Shopping list text and QR code PNG generator
├── data/
│   └── fridgequest.json   # Saved user data
├── tests/
│   ├── test_api.py
│   ├── test_models.py
│   ├── test_logic.py
│   └── test_qr_export.py
├── .streamlit/
│   └── config.toml        # Calm green Streamlit theme
├── pyproject.toml
├── requirements.txt
└── README.md
```
