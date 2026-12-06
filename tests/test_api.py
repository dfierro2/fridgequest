# test_api.py
# Tests for the functions that clean API data (no internet needed).

import unittest
from fridgequest.api import extract_ingredients, simplify_meal

# A small fake recipe that looks like the real API data
FAKE_MEAL = {
    "idMeal": "123",
    "strMeal": "Test Pasta",
    "strArea": "Italian",
    "strMealThumb": "https://example.com/pasta.jpg",
    "strInstructions": "Cook it.",
    "strIngredient1": "Spinach",
    "strIngredient2": " Cream ",
    "strIngredient3": "",
    "strIngredient4": None,
}


class TestApiHelpers(unittest.TestCase):

    def test_extract_ingredients_skips_empty_fields(self):
        # Empty and None fields are ignored, names are cleaned
        self.assertEqual(extract_ingredients(FAKE_MEAL), ["spinach", "cream"])

    def test_simplify_meal_uses_simple_keys(self):
        meal = simplify_meal(FAKE_MEAL)
        self.assertEqual(meal["name"], "Test Pasta")
        self.assertEqual(meal["area"], "Italian")

    def test_simplify_meal_prefers_country(self):
        # Newer API data: strArea is None, the country is in strCountry
        meal = simplify_meal({**FAKE_MEAL, "strArea": None, "strCountry": "Colombia"})
        self.assertEqual(meal["area"], "Colombia")

    def test_simplify_meal_unknown_area(self):
        # Neither field filled -> "Unknown" instead of None
        meal = simplify_meal({**FAKE_MEAL, "strArea": None})
        self.assertEqual(meal["area"], "Unknown")


if __name__ == "__main__":
    unittest.main()