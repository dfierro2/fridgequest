"""
The two classes of FridgeQuest:
- Ingredient: one food item with a name and a status
- Fridge: a list of ingredients
"""

# How fresh an ingredient is
VALID_STATUSES = ["fresh", "soon", "urgent"]


class Ingredient:
    """This class is for one food item, like milk or rice.
    It has a name and a status.
    """

    def __init__(self, name, status="fresh"):
        """Creates the ingredient and checks that the status is valid."""
        if status not in VALID_STATUSES:
            raise ValueError(f"Status must be one of {VALID_STATUSES}, not '{status}'")
        # Names are always saved in lowercase, so "Rice" and "rice" are the same
        self.name = name.lower().strip()
        self.status = status

    def __str__(self):
        """Decides what print() shows, e.g. "milk (soon)"."""
        return f"{self.name} ({self.status})"

    def to_dict(self):
        """Turns the ingredient into a dictionary, so we can save it."""
        return {"name": self.name, "status": self.status}

    @classmethod
    def from_dict(cls, data):
        """Turns a dictionary back into an ingredient when we load the data."""
        return cls(data["name"], data["status"])


class Fridge:
    """This class is for all ingredients together. It keeps them in one list."""

    def __init__(self):
        """Creates an empty fridge."""
        self.ingredients = []

    def __len__(self):
        """Counts how many ingredients are in the fridge."""
        return len(self.ingredients)

    def __str__(self):
        """Decides what print() shows, e.g. "Fridge with 3 item(s)"."""
        return f"Fridge with {len(self.ingredients)} item(s)"

    def find(self, name):
        """Looks for an ingredient by its name.
        Returns None if it is not in the fridge.
        """
        name = name.lower().strip()
        for ingredient in self.ingredients:
            if ingredient.name == name:
                return ingredient
        return None

    def add(self, ingredient):
        """Puts an ingredient in the fridge, but not twice.
        Returns False if it is already there.
        """
        if self.find(ingredient.name) is not None:
            return False
        self.ingredients.append(ingredient)
        return True

    def remove(self, name):
        """Takes an ingredient out of the fridge.
        Returns False if it was not found.
        """
        ingredient = self.find(name)
        if ingredient is None:
            return False
        self.ingredients.remove(ingredient)
        return True

    def change_status(self, name, new_status):
        """Changes the status, for example from "fresh" to "soon".
        Returns False if the ingredient was not found.
        """
        if new_status not in VALID_STATUSES:
            raise ValueError(f"Status must be one of {VALID_STATUSES}, not '{new_status}'")
        ingredient = self.find(name)
        if ingredient is None:
            return False
        ingredient.status = new_status
        return True

    def get_by_status(self, *statuses):
        """Gets only the ingredients with these statuses, e.g. all urgent ones."""
        return [i for i in self.ingredients if i.status in statuses]

    def get_names(self):
        """Gets all names as a set, so we can compare them with a recipe."""
        return {i.name for i in self.ingredients}

    def status_counts(self):
        """Counts the ingredients of each status, e.g. {"fresh": 3, "soon": 1, "urgent": 0}."""
        return {status: len(self.get_by_status(status)) for status in VALID_STATUSES}

    def to_list(self):
        """Turns the fridge into a list of dictionaries, so we can save it."""
        return [i.to_dict() for i in self.ingredients]

    @classmethod
    def from_list(cls, data):
        """Builds the fridge again from that list when we load the data."""
        fridge = cls()
        for item in data:
            fridge.add(Ingredient.from_dict(item))
        return fridge
