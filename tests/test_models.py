# Tests for the classes Ingredient and Fridge

import unittest

from fridgequest.models import Ingredient, Fridge


class TestIngredient(unittest.TestCase):

    def test_name_is_lowercase(self):
        ingredient = Ingredient("  Spinach  ", "fresh")
        self.assertEqual(ingredient.name, "spinach")

    def test_default_status_is_fresh(self):
        ingredient = Ingredient("eggs")
        self.assertEqual(ingredient.status, "fresh")

    def test_invalid_status(self):
        with self.assertRaises(ValueError):
            Ingredient("eggs", "rotten")

    def test_str(self):
        ingredient = Ingredient("milk", "soon")
        self.assertEqual(str(ingredient), "milk (soon)")

    def test_to_dict(self):
        ingredient = Ingredient("eggs", "urgent")
        self.assertEqual(ingredient.to_dict(), {"name": "eggs", "status": "urgent"})

    def test_from_dict(self):
        ingredient = Ingredient.from_dict({"name": "milk", "status": "soon"})
        self.assertEqual(ingredient.name, "milk")
        self.assertEqual(ingredient.status, "soon")


class TestFridge(unittest.TestCase):

    def setUp(self):
        # setUp runs before every test: a fridge with three ingredients
        self.fridge = Fridge()
        self.fridge.add(Ingredient("spinach", "urgent"))
        self.fridge.add(Ingredient("eggs", "fresh"))
        self.fridge.add(Ingredient("milk", "soon"))

    def test_len(self):
        self.assertEqual(len(self.fridge), 3)

    def test_str(self):
        self.assertEqual(str(self.fridge), "Fridge with 3 item(s)")

    def test_add_duplicate(self):
        # "Spinach" is already in the fridge, so it is not added again
        self.assertFalse(self.fridge.add(Ingredient("Spinach", "fresh")))
        self.assertEqual(len(self.fridge), 3)

    def test_find(self):
        self.assertEqual(self.fridge.find("Eggs").name, "eggs")
        self.assertIsNone(self.fridge.find("butter"))

    def test_remove(self):
        self.assertTrue(self.fridge.remove("eggs"))
        self.assertEqual(len(self.fridge), 2)

    def test_remove_not_found(self):
        self.assertFalse(self.fridge.remove("butter"))

    def test_change_status(self):
        self.assertTrue(self.fridge.change_status("eggs", "urgent"))
        self.assertEqual(self.fridge.find("eggs").status, "urgent")

    def test_change_status_invalid(self):
        with self.assertRaises(ValueError):
            self.fridge.change_status("eggs", "expired")

    def test_change_status_not_found(self):
        self.assertFalse(self.fridge.change_status("butter", "fresh"))

    def test_get_by_status(self):
        urgent = self.fridge.get_by_status("urgent")
        self.assertEqual(len(urgent), 1)
        self.assertEqual(urgent[0].name, "spinach")

    def test_get_by_two_statuses(self):
        names = [i.name for i in self.fridge.get_by_status("urgent", "soon")]
        self.assertEqual(names, ["spinach", "milk"])

    def test_get_names(self):
        self.assertEqual(self.fridge.get_names(), {"spinach", "eggs", "milk"})

    def test_status_counts(self):
        self.assertEqual(self.fridge.status_counts(), {"fresh": 1, "soon": 1, "urgent": 1})

    def test_to_list_and_from_list(self):
        # Save the fridge as a list and build it again: nothing should be lost
        rebuilt = Fridge.from_list(self.fridge.to_list())
        self.assertEqual(rebuilt.get_names(), {"spinach", "eggs", "milk"})


if __name__ == "__main__":
    unittest.main()
