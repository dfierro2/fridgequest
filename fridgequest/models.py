"""
The two classes of FridgeQuest:
- Ingredient: one food item with a name and a status
- Fridge: a list of ingredients
"""

# How fresh an ingredient is
VALID_STATUSES = ["fresh", "soon", "urgent"]


class Ingredient:
    def __init__(self, name, status="fresh"):
        if status not in VALID_STATUSES:
            raise ValueError(f"Status must be one of {VALID_STATUSES}, not '{status}'")
        # Names are always saved in lowercase, so "Rice" and "rice" are the same
        self.name = name.lower().strip()
        self.status = status

    def __str__(self):
        return f"{self.name} ({self.status})"

    def to_dict(self):
        """Turn the ingredient into a dictionary, so we can save it as JSON."""
        return {"name": self.name, "status": self.status}

    @classmethod
    def from_dict(cls, data):
        """Create an ingredient from a dictionary that was loaded from JSON."""
        return cls(data["name"], data["status"])


class Fridge:
    def __init__(self):
        self.ingredients = []

    def __len__(self):
        return len(self.ingredients)

    def __str__(self):
        return f"Fridge with {len(self.ingredients)} item(s)"

    def find(self, name):
        """Return the ingredient with this name, or None if it is not in the fridge."""
        name = name.lower().strip()
        for ingredient in self.ingredients:
            if ingredient.name == name:
                return ingredient
        return None

    def add(self, ingredient):
        """Add an ingredient. Returns False if it is already in the fridge."""
        if self.find(ingredient.name) is not None:
            return False
        self.ingredients.append(ingredient)
        return True

    def remove(self, name):
        """Remove an ingredient. Returns False if it was not found."""
        ingredient = self.find(name)
        if ingredient is None:
            return False
        self.ingredients.remove(ingredient)
        return True

    def change_status(self, name, new_status):
        """Change the status of an ingredient. Returns False if it was not found."""
        if new_status not in VALID_STATUSES:
            raise ValueError(f"Status must be one of {VALID_STATUSES}, not '{new_status}'")
        ingredient = self.find(name)
        if ingredient is None:
            return False
        ingredient.status = new_status
        return True

    def get_by_status(self, *statuses):
        """Return all ingredients that have one of the given statuses."""
        return [i for i in self.ingredients if i.status in statuses]

    def get_names(self):
        """Return the names of all ingredients as a set."""
        return {i.name for i in self.ingredients}

    def status_counts(self):
        """Count the ingredients per status, e.g. {"fresh": 3, "soon": 1, "urgent": 0}."""
        return {status: len(self.get_by_status(status)) for status in VALID_STATUSES}

    def to_list(self):
        """Turn the whole fridge into a list of dictionaries (for JSON)."""
        return [i.to_dict() for i in self.ingredients]

    @classmethod
    def from_list(cls, data):
        """Create a fridge from a list of dictionaries that was loaded from JSON."""
        fridge = cls()
        for item in data:
            fridge.add(Ingredient.from_dict(item))
        return fridge
