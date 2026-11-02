# test_logic.py
# Tests for the rescue logic, using small fake recipes (no internet needed).

import unittest

from fridgequest.models import Fridge, Ingredient
from fridgequest.storage import empty_data
from fridgequest.logic import (
    unvisited_areas,
    passport_progress,
    record_cooking,
    most_common,
    get_stats,
)

PASTA = {"name": "Spinach Pasta", "ingredients": ["spinach", "cream", "pasta", "salt"]}
OMELETTE = {"name": "Omelette", "ingredients": ["eggs", "spinach"]}
CAKE = {"name": "Cake", "ingredients": ["flour", "sugar", "eggs"]}
TACOS = {"name": "Tacos", "area": "Mexican"}
PIZZA = {"name": "Pizza", "area": "Italian"}


class TestPassportAndStats(unittest.TestCase):

    def setUp(self):
        # Every test starts with empty data
        self.data = empty_data()

    def test_record_cooking_gives_new_stamp(self):
        is_new = record_cooking(self.data, TACOS, ["onion"])
        self.assertTrue(is_new)
        self.assertEqual(self.data["passport"], ["Mexican"])

    def test_same_country_gives_no_second_stamp(self):
        record_cooking(self.data, TACOS, [])
        is_new = record_cooking(self.data, TACOS, [])

        # No new stamp, but both meals are in the history
        self.assertFalse(is_new)
        self.assertEqual(len(self.data["passport"]), 1)
        self.assertEqual(len(self.data["history"]), 2)

    def test_unvisited_areas(self):
        result = unvisited_areas(["Thai", "Italian", "Mexican"], ["Mexican"])
        self.assertEqual(result, ["Italian", "Thai"])

    def test_passport_progress(self):
        self.assertEqual(passport_progress(["Thai", "Italian", "Mexican"], ["Thai"]), (1, 3))

    def test_most_common_empty_list(self):
        self.assertIsNone(most_common([]))

    def test_get_stats(self):
        record_cooking(self.data, TACOS, ["onion", "tomato"])
        record_cooking(self.data, TACOS, ["onion"])
        record_cooking(self.data, PIZZA, [])

        stats = get_stats(self.data)
        self.assertEqual(stats["cooked"], 3)
        self.assertEqual(stats["rescued"], 3)
        self.assertEqual(stats["favorite_area"], "Mexican")
        
if __name__ == "__main__":
    unittest.main()