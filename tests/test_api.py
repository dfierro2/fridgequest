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
    """Tests for the functions that clean the recipes."""

    def test_extract_ingredients_skips_empty_fields(self):
        """Checks that empty fields are skipped and names are cleaned."""
        self.assertEqual(extract_ingredients(EXAMPLE_MEAL), ["spinach", "cream"])

    def test_simplify_meal_uses_simple_keys(self):
        """Checks that the recipe gets short names like "name" and "area"."""
        meal = simplify_meal(EXAMPLE_MEAL)
        self.assertEqual(meal["name"], "Test Pasta")
        self.assertEqual(meal["area"], "Italian")

    def test_simplify_meal_prefers_country(self):
        """Checks that the country comes from strCountry if strArea is empty."""
        meal = dict(EXAMPLE_MEAL)
        meal["strArea"] = None
        meal["strCountry"] = "Colombia"
        self.assertEqual(simplify_meal(meal)["area"], "Colombia")

    def test_simplify_meal_unknown_area(self):
        """Checks that we get "Unknown" if there is no country."""
        meal = dict(EXAMPLE_MEAL)
        meal["strArea"] = None
        self.assertEqual(simplify_meal(meal)["area"], "Unknown")

    def test_extract_measures(self):
        """Checks that each ingredient gets its amount, without extra spaces."""
        self.assertEqual(extract_measures(EXAMPLE_MEAL), {"spinach": "200g", "cream": "1 cup"})

    def test_split_steps_by_line(self):
        """Checks that every line becomes one step."""
        text = "Boil water.\r\n\r\nAdd pasta.\r\nServe."
        self.assertEqual(split_steps(text), ["Boil water.", "Add pasta.", "Serve."])

    def test_split_steps_removes_step_numbers(self):
        """Checks that lines like "STEP 2" and numbers like "3." are removed."""
        text = "1\r\nBoil water.\r\nSTEP 2\r\nAdd pasta.\r\n3. Serve."
        self.assertEqual(split_steps(text), ["Boil water.", "Add pasta.", "Serve."])

    def test_split_steps_empty(self):
        """Checks that no text gives an empty list."""
        self.assertEqual(split_steps(None), [])

    def test_ingredient_image_url(self):
        """Checks that the space in "olive oil" becomes %20."""
        url = ingredient_image_url("olive oil")
        self.assertEqual(url, "https://www.themealdb.com/images/ingredients/olive%20oil-small.png")


if __name__ == "__main__":
    unittest.main()
