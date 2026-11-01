# Unit tests for the Ingredient and Fridge classes.

import unittest
from fridgequest.models import Fridge, Ingredient


class TestFridge(unittest.TestCase):

    def test_add_ignores_duplicates(self):
        fridge = Fridge()
        fridge.add(Ingredient("eggs"))

        # Same name with different spelling should not be added again
        self.assertFalse(fridge.add(Ingredient(" EGGS ")))
        self.assertEqual(len(fridge.ingredients), 1)

    def test_remove_missing_ingredient(self):
        fridge = Fridge()

        # Removing something that is not in the fridge should fail
        self.assertFalse(fridge.remove("milk"))

    def test_update_status_rejects_invalid(self):
        fridge = Fridge()
        fridge.add(Ingredient("eggs"))

        # "rotten" is not an allowed status
        self.assertFalse(fridge.update_status("eggs", "rotten"))

        # The old status must stay the same
        self.assertEqual(fridge.find("eggs").status, "fresh")

    def test_most_urgent_prefers_urgent(self):
        fridge = Fridge()
        fridge.add(Ingredient("milk", "soon"))
        fridge.add(Ingredient("spinach", "urgent"))

        # "urgent" comes before "soon", even if it was added later
        self.assertEqual(fridge.most_urgent().name, "spinach")

    def test_most_urgent_none_when_all_fresh(self):
        fridge = Fridge()
        fridge.add(Ingredient("eggs"))
        fridge.add(Ingredient("cheese"))

        # Nothing needs to be rescued
        self.assertIsNone(fridge.most_urgent())

    def test_names_returns_set(self):
        fridge = Fridge()
        fridge.add(Ingredient("Eggs"))
        fridge.add(Ingredient("milk"))

        # Names are cleaned (lowercase) and returned as a set
        self.assertEqual(fridge.names(), {"eggs", "milk"})


if __name__ == "__main__":
    unittest.main()