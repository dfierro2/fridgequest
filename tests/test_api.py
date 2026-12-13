# Tests for the functions that clean the API data (no internet needed)

import unittest
from fridgequest.api import (extract_ingredients, extract_measures, simplify_meal,
                             split_steps, ingredient_image_url)

# One example recipe, written by hand in the same format as the API.
# We know exactly what is inside, so we know what the functions must return.
# The app itself always uses the real recipes from TheMealDB.
EXAMPLE_MEAL = {
    "idMeal": "123",
    "strMeal": "Test Pasta",
    "strArea": "Italian",
    "strMealThumb": "https://example.com/pasta.jpg",
    "strInstructions": "Cook it.",
    "strIngredient1": "Spinach",
    "strIngredient2": " Cream ",
    "strIngredient3": "",
    "strIngredient4": None,
    "strMeasure1": "200g",
    "strMeasure2": " 1 cup ",
}


class TestApiHelpers(unittest.TestCase):

    def test_extract_ingredients_skips_empty_fields(self):
        # Empty and None fields are ignored, names are cleaned
        self.assertEqual(extract_ingredients(EXAMPLE_MEAL), ["spinach", "cream"])

    def test_simplify_meal_uses_simple_keys(self):
        meal = simplify_meal(EXAMPLE_MEAL)
        self.assertEqual(meal["name"], "Test Pasta")
        self.assertEqual(meal["area"], "Italian")

    def test_simplify_meal_prefers_country(self):
        # Newer API data: strArea is None, the country is in strCountry
        meal = dict(EXAMPLE_MEAL)
        meal["strArea"] = None
        meal["strCountry"] = "Colombia"
        self.assertEqual(simplify_meal(meal)["area"], "Colombia")

    def test_simplify_meal_unknown_area(self):
        # Both fields are empty, so we get "Unknown"
        meal = dict(EXAMPLE_MEAL)
        meal["strArea"] = None
        self.assertEqual(simplify_meal(meal)["area"], "Unknown")

    def test_extract_measures(self):
        # Each ingredient gets its amount, cleaned of spaces
        self.assertEqual(extract_measures(EXAMPLE_MEAL), {"spinach": "200g", "cream": "1 cup"})

    def test_split_steps_by_line(self):
        text = "Boil water.\r\n\r\nAdd pasta.\r\nServe."
        self.assertEqual(split_steps(text), ["Boil water.", "Add pasta.", "Serve."])

    def test_split_steps_removes_step_numbers(self):
        # Lines like "1" or "STEP 2" are dropped, "3. " at the start is removed
        text = "1\r\nBoil water.\r\nSTEP 2\r\nAdd pasta.\r\n3. Serve."
        self.assertEqual(split_steps(text), ["Boil water.", "Add pasta.", "Serve."])

    def test_split_steps_empty(self):
        self.assertEqual(split_steps(None), [])

    def test_ingredient_image_url(self):
        url = ingredient_image_url("olive oil")
        self.assertEqual(url, "https://www.themealdb.com/images/ingredients/olive%20oil-small.png")


if __name__ == "__main__":
    unittest.main()
