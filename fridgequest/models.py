# Classes that describe what is inside the fridge.

# Possible states of an ingredient (a tuple, because they never change)
VALID_STATUSES = ("fresh", "soon", "urgent")

# Icon shown next to each state
STATUS_ICONS = {"fresh": "🟢", "soon": "🟡", "urgent": "🔴"}


def clean_name(name):
    # Remove extra spaces and use lowercase, so "Eggs " and "eggs" are the same
    return name.strip().lower()


def is_valid_status(status):
    # True if the status is one of the allowed ones
    return status in VALID_STATUSES


class Ingredient:
    def __init__(self, name, status="fresh"):
        self.name = clean_name(name)
        self.status = status

    def to_dict(self):
        # Convert to a dictionary so it can be saved as JSON
        return {"name": self.name, "status": self.status}

    def __str__(self):
        # Text shown when the ingredient is printed, e.g. "🔴 spinach"
        return f"{STATUS_ICONS[self.status]} {self.name}"


class Fridge:
    def __init__(self):
        # All ingredients currently in the fridge
        self.ingredients = []

    def find(self, name):
        # Return the ingredient with this name, or None if it is not in the fridge
        name = clean_name(name)
        for ingredient in self.ingredients:
            if ingredient.name == name:
                return ingredient
        return None

    def add(self, ingredient):
        # Do not add the same ingredient twice
        if self.find(ingredient.name) is not None:
            return False
        self.ingredients.append(ingredient)
        return True

    def remove(self, name):
        ingredient = self.find(name)
        if ingredient is None:
            return False
        self.ingredients.remove(ingredient)
        return True

    def update_status(self, name, new_status):
        # Only change the status if it is valid and the ingredient exists
        if not is_valid_status(new_status):
            return False
        ingredient = self.find(name)
        if ingredient is None:
            return False
        ingredient.status = new_status
        return True

    def names(self):
        # Set of all names, used later to compare with recipe ingredients
        return set([ingredient.name for ingredient in self.ingredients])

    def by_status(self, status):
        # All ingredients with the given status
        return [ingredient for ingredient in self.ingredients if ingredient.status == status]

    def most_urgent(self):
        # Check "urgent" first, then "soon"
        for status in ("urgent", "soon"):
            found = self.by_status(status)
            if found:
                return found[0]
        # Nothing needs to be rescued
        return None

    def to_list(self):
        # List of dictionaries, ready to be saved as JSON
        return [ingredient.to_dict() for ingredient in self.ingredients]