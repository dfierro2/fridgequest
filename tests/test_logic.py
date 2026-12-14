# Tests for the logic: rescue, passport and statistics

import unittest

from fridgequest.models import Ingredient, Fridge
from fridgequest.logic import (
    compute_rescue,
    rank_recipes,
    stamp_passport,
    pick_next_destination,
    compute_statistics,
    countries_with_recipes,
    recipes_from_country,
    rescue_suggestions,
    take_turns,
    favorite_country,
)


class TestComputeRescue(unittest.TestCase):
    """Tests for comparing a recipe with the fridge."""

    def test_basic_ingredients_are_never_missing(self):
        """Water, salt and pepper should not end up on the shopping list."""
        recipe = {"pasta", "warm water", "salt", "black pepper"}
        _, _, missing = compute_rescue(recipe, set(), set())
        self.assertEqual(missing, {"pasta"})

    def test_pantry_is_never_missing(self):
        """Sugar is in the pantry, so only the butter is missing."""
        recipe = {"sugar", "butter"}
        _, _, missing = compute_rescue(recipe, set(), set(), {"sugar"})
        self.assertEqual(missing, {"butter"})

    def test_mixed_rescue(self):
        """Recipe needs 4 items: 1 rescued, 1 available, 2 missing."""
        recipe_ings = {"spinach", "cream", "garlic", "pasta"}
        fridge_names = {"spinach", "garlic", "eggs"}
        urgent_or_soon = {"spinach"}

        rescued, available, missing = compute_rescue(
            recipe_ings, fridge_names, urgent_or_soon
        )
        self.assertEqual(rescued, {"spinach"})
        self.assertEqual(available, {"garlic"})
        self.assertEqual(missing, {"cream", "pasta"})

    def test_all_missing(self):
        """The fridge is empty, so everything is missing."""
        rescued, available, missing = compute_rescue(
            {"butter", "flour"}, set(), set()
        )
        self.assertEqual(rescued, set())
        self.assertEqual(available, set())
        self.assertEqual(missing, {"butter", "flour"})

    def test_all_rescued(self):
        """Every ingredient is urgent, so all are rescued and nothing is missing."""
        rescued, available, missing = compute_rescue(
            {"spinach", "milk"},
            {"spinach", "milk"},
            {"spinach", "milk"},
        )
        self.assertEqual(rescued, {"spinach", "milk"})
        self.assertEqual(available, set())
        self.assertEqual(missing, set())

    def test_empty_recipe(self):
        """A recipe with no ingredients produces empty sets."""
        rescued, available, missing = compute_rescue(set(), {"eggs"}, {"eggs"})
        self.assertEqual(rescued, set())
        self.assertEqual(available, set())
        self.assertEqual(missing, set())


class TestRankRecipes(unittest.TestCase):
    """Tests for the order of the recipes."""

    def test_ranking_order(self):
        """Recipe B rescues more, so it comes before recipe A."""
        fridge = Fridge()
        fridge.add(Ingredient("spinach", "urgent"))
        fridge.add(Ingredient("garlic", "soon"))
        fridge.add(Ingredient("eggs", "fresh"))

        recipes = [
            # Recipe A: matches nothing urgent
            {"name": "A", "area": "X", "ingredients": ["butter", "flour"]},
            # Recipe B: rescues spinach (urgent) + garlic (soon)
            {"name": "B", "area": "Y", "ingredients": ["spinach", "garlic", "cream"]},
        ]

        ranked = rank_recipes(recipes, fridge)
        self.assertEqual(ranked[0][0]["name"], "B")
        self.assertEqual(ranked[0][1], {"spinach", "garlic"})  # rescued set

    def test_tiebreak_by_missing(self):
        """When rescued counts are equal, fewer missing items wins."""
        fridge = Fridge()
        fridge.add(Ingredient("spinach", "urgent"))

        recipes = [
            {"name": "A", "area": "X", "ingredients": ["spinach", "x", "y", "z"]},
            {"name": "B", "area": "Y", "ingredients": ["spinach", "x"]},
        ]

        ranked = rank_recipes(recipes, fridge)
        # Both rescue 1 ingredient, but B is missing 1 and A is missing 3
        self.assertEqual(ranked[0][0]["name"], "B")

    def test_pantry_changes_the_order(self):
        """With x, y and z in the pantry, A is missing nothing and wins."""
        fridge = Fridge()
        fridge.add(Ingredient("spinach", "urgent"))

        recipes = [
            {"name": "B", "area": "Y", "ingredients": ["spinach", "w"]},
            {"name": "A", "area": "X", "ingredients": ["spinach", "x", "y", "z"]},
        ]

        ranked = rank_recipes(recipes, fridge, pantry={"x", "y", "z"})
        self.assertEqual(ranked[0][0]["name"], "A")
        self.assertEqual(ranked[0][3], set())  # missing set


class TestTakeTurns(unittest.TestCase):
    """The next recipe should rescue a different ingredient."""

    def test_ingredients_take_turns(self):
        """Checks that milk and rice take turns and the rest comes last."""
        suggestions = [
            ({"name": "A1"}, {"milk"}, set(), set()),
            ({"name": "A2"}, {"milk"}, set(), set()),
            ({"name": "B1"}, {"rice"}, set(), set()),
            ({"name": "C1"}, set(), {"eggs"}, set()),
        ]
        names = [result[0]["name"] for result in take_turns(suggestions)]
        self.assertEqual(names, ["A1", "B1", "A2", "C1"])

    def test_nothing_is_lost(self):
        """Checks that all five recipes are still there after mixing."""
        suggestions = [({"name": str(i)}, {"milk"}, set(), set()) for i in range(5)]
        self.assertEqual(len(take_turns(suggestions)), 5)


class TestStampPassport(unittest.TestCase):
    """Tests for adding stamps to the passport."""

    def test_new_stamp(self):
        """Checks that a new country is added."""
        passport = ["Italian"]
        self.assertTrue(stamp_passport(passport, "Mexican"))
        self.assertIn("Mexican", passport)

    def test_duplicate_stamp(self):
        """Checks that the same country is not added twice."""
        passport = ["Italian"]
        self.assertFalse(stamp_passport(passport, "Italian"))
        self.assertEqual(len(passport), 1)

    def test_empty_passport(self):
        """Checks that the first stamp works."""
        passport = []
        self.assertTrue(stamp_passport(passport, "Japanese"))
        self.assertEqual(passport, ["Japanese"])


class TestPickNextDestination(unittest.TestCase):
    """Tests for choosing a new country."""

    def test_picks_unvisited(self):
        """Checks that we only get a country we have not visited."""
        dest = pick_next_destination(
            ["Italian", "Mexican", "Japanese"], ["Italian"]
        )
        self.assertIn(dest, ["Mexican", "Japanese"])

    def test_all_visited_returns_none(self):
        """Checks that we get None if we visited every country."""
        dest = pick_next_destination(["Italian"], ["Italian"])
        self.assertIsNone(dest)

    def test_empty_areas(self):
        """Checks that we get None if there are no countries."""
        dest = pick_next_destination([], [])
        self.assertIsNone(dest)


class TestComputeStatistics(unittest.TestCase):
    """Tests for the numbers on the progress page."""

    def test_basic_stats(self):
        """Checks all numbers after cooking two meals."""
        history = [
            {"recipe": "Pasta", "area": "Italian", "rescued": ["spinach", "cream"]},
            {"recipe": "Tacos", "area": "Mexican", "rescued": ["spinach"]},
        ]
        passport = ["Italian", "Mexican"]
        fridge = Fridge()
        fridge.add(Ingredient("eggs", "urgent"))

        stats = compute_statistics(history, passport, fridge)

        self.assertEqual(stats["recipes_cooked"], 2)
        self.assertEqual(stats["ingredients_rescued"], 3)
        self.assertEqual(stats["countries_visited"], 2)
        self.assertEqual(stats["fridge_size"], 1)
        self.assertEqual(stats["urgent_count"], 1)
        # "spinach" was rescued twice, so it is the top ingredient
        self.assertEqual(stats["top_rescued"], "spinach")

    def test_empty_history(self):
        """Checks that the numbers are 0 if nothing was cooked."""
        stats = compute_statistics([], [], Fridge())
        self.assertEqual(stats["recipes_cooked"], 0)
        self.assertEqual(stats["ingredients_rescued"], 0)
        self.assertIsNone(stats["top_rescued"])

    def test_passport_is_a_copy(self):
        """The returned passport list should be a copy, not the original."""
        original = ["Italian"]
        stats = compute_statistics([], original, Fridge())
        stats["passport"].append("Mexican")
        self.assertEqual(len(original), 1)  # original unaffected



class TestCountries(unittest.TestCase):
    """Tests for listing countries and filtering recipes by country."""

    RECIPES = [
        {"name": "Pizza", "area": "Italy"},
        {"name": "Pasta", "area": "Italy"},
        {"name": "Tacos", "area": "Mexico"},
        {"name": "Mystery", "area": "Unknown"},
    ]

    def test_countries_are_unique_and_sorted(self):
        """Checks that every country appears once, sorted and without "Unknown"."""
        self.assertEqual(countries_with_recipes(self.RECIPES), ["Italy", "Mexico"])

    def test_recipes_from_country(self):
        """Checks that we only get the recipes from Italy."""
        names = [r["name"] for r in recipes_from_country(self.RECIPES, "Italy")]
        self.assertEqual(names, ["Pizza", "Pasta"])



class TestRescueSuggestions(unittest.TestCase):
    """Rescue mode shows every recipe that uses something from the fridge."""

    def test_keeps_only_recipes_that_use_the_fridge(self):
        """Checks that recipes without food from the fridge are left out."""
        fridge = Fridge()
        fridge.add(Ingredient("rice", "soon"))
        fridge.add(Ingredient("milk", "fresh"))
        recipes = [
            {"name": "Pizza", "ingredients": ["flour", "cheese"]},
            {"name": "Latte", "ingredients": ["milk", "coffee"]},
            {"name": "Rice pudding", "ingredients": ["rice", "milk", "sugar"]},
        ]
        names = [entry[0]["name"] for entry in rescue_suggestions(recipes, fridge)]
        # Pizza uses nothing from the fridge, rice pudding saves the rice
        self.assertEqual(names, ["Rice pudding", "Latte"])


class TestFavoriteCountry(unittest.TestCase):
    """The favorite is the most cooked country. In a tie the latest one wins."""

    def test_most_cooked_wins(self):
        """Checks that the country with the most meals wins."""
        history = [{"area": "Italy"}, {"area": "Mexico"}, {"area": "Italy"}]
        self.assertEqual(favorite_country(history), "Italy")

    def test_tie_takes_most_recent(self):
        """Checks that the latest country wins in a tie."""
        history = [{"area": "Colombia"}, {"area": "Venezuela"}, {"area": "France"}]
        self.assertEqual(favorite_country(history), "France")

    def test_empty_history(self):
        """Checks that we get None if nothing was cooked."""
        self.assertIsNone(favorite_country([]))


if __name__ == "__main__":
    unittest.main()
