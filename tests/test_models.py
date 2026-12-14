# Tests for the classes Ingredient and Fridge

import unittest

from fridgequest.models import Ingredient, Fridge


class TestIngredient(unittest.TestCase):
    """Tests for one food item."""

    def test_name_is_lowercase(self):
        """Checks that the name is lowercase and has no extra spaces."""
        ingredient = Ingredient("  Spinach  ", "fresh")
        self.assertEqual(ingredient.name, "spinach")

    def test_default_status_is_fresh(self):
        """Checks that the status is "fresh" if we don't give one."""
        ingredient = Ingredient("eggs")
        self.assertEqual(ingredient.status, "fresh")

    def test_invalid_status(self):
        """Checks that a wrong status gives an error."""
        with self.assertRaises(ValueError):
            Ingredient("eggs", "rotten")

    def test_str(self):
        """Checks the text that print() shows."""
        ingredient = Ingredient("milk", "soon")
        self.assertEqual(str(ingredient), "milk (soon)")

    def test_to_dict(self):
        """Checks that the ingredient becomes a dictionary."""
        ingredient = Ingredient("eggs", "urgent")
        self.assertEqual(ingredient.to_dict(), {"name": "eggs", "status": "urgent"})

    def test_from_dict(self):
        """Checks that a dictionary becomes an ingredient again."""
        ingredient = Ingredient.from_dict({"name": "milk", "status": "soon"})
        self.assertEqual(ingredient.name, "milk")
        self.assertEqual(ingredient.status, "soon")


class TestFridge(unittest.TestCase):
    """Tests for the fridge with all its ingredients."""

    def setUp(self):
        """Runs before every test: creates a fridge with three ingredients."""
        self.fridge = Fridge()
        self.fridge.add(Ingredient("spinach", "urgent"))
        self.fridge.add(Ingredient("eggs", "fresh"))
        self.fridge.add(Ingredient("milk", "soon"))

    def test_len(self):
        """Checks that the fridge counts its ingredients."""
        self.assertEqual(len(self.fridge), 3)

    def test_str(self):
        """Checks the text that print() shows."""
        self.assertEqual(str(self.fridge), "Fridge with 3 item(s)")

    def test_add_duplicate(self):
        """Checks that the same ingredient is not added twice."""
        self.assertFalse(self.fridge.add(Ingredient("Spinach", "fresh")))
        self.assertEqual(len(self.fridge), 3)

    def test_find(self):
        """Checks that we find an ingredient, or get None if it is not there."""
        self.assertEqual(self.fridge.find("Eggs").name, "eggs")
        self.assertIsNone(self.fridge.find("butter"))

    def test_remove(self):
        """Checks that an ingredient is taken out."""
        self.assertTrue(self.fridge.remove("eggs"))
        self.assertEqual(len(self.fridge), 2)

    def test_remove_not_found(self):
        """Checks that we get False if the ingredient is not there."""
        self.assertFalse(self.fridge.remove("butter"))

    def test_change_status(self):
        """Checks that the status changes."""
        self.assertTrue(self.fridge.change_status("eggs", "urgent"))
        self.assertEqual(self.fridge.find("eggs").status, "urgent")

    def test_change_status_invalid(self):
        """Checks that a wrong status gives an error."""
        with self.assertRaises(ValueError):
            self.fridge.change_status("eggs", "expired")

    def test_change_status_not_found(self):
        """Checks that we get False if the ingredient is not there."""
        self.assertFalse(self.fridge.change_status("butter", "fresh"))

    def test_get_by_status(self):
        """Checks that we get only the urgent ingredients."""
        urgent = self.fridge.get_by_status("urgent")
        self.assertEqual(len(urgent), 1)
        self.assertEqual(urgent[0].name, "spinach")

    def test_get_by_two_statuses(self):
        """Checks that we can ask for two statuses at once."""
        names = [i.name for i in self.fridge.get_by_status("urgent", "soon")]
        self.assertEqual(names, ["spinach", "milk"])

    def test_get_names(self):
        """Checks that we get all names as a set."""
        self.assertEqual(self.fridge.get_names(), {"spinach", "eggs", "milk"})

    def test_status_counts(self):
        """Checks how many ingredients each status has."""
        self.assertEqual(self.fridge.status_counts(), {"fresh": 1, "soon": 1, "urgent": 1})

    def test_to_list_and_from_list(self):
        """Saves the fridge as a list and builds it again: nothing should be lost."""
        rebuilt = Fridge.from_list(self.fridge.to_list())
        self.assertEqual(rebuilt.get_names(), {"spinach", "eggs", "milk"})


if __name__ == "__main__":
    unittest.main()
