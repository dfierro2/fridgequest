"""
Data models for FridgeQuest.

Two classes live here:
  - Ingredient: a single item with a name and a freshness status.
  - Fridge: an ordered collection of Ingredients with lookup helpers.

Both classes know how to convert themselves to/from plain dicts so that
the storage layer can serialise them as JSON without extra work.
"""

# The only statuses the game recognises, in order of urgency.
VALID_STATUSES = ("fresh", "soon", "urgent")


# ── Ingredient ───────────────────────────────────────────────────────────

class Ingredient:
    """Represents a single ingredient with a freshness status.

    Attributes:
        name (str):   ingredient name, always stored in lowercase.
        status (str): one of 'fresh', 'soon', or 'urgent'.
    """

    def __init__(self, name: str, status: str = "fresh"):
        # Normalise the name so "Spinach" and "spinach" are treated equally.
        self.name = name.lower().strip()

        if status not in VALID_STATUSES:
            raise ValueError(f"Status must be one of {VALID_STATUSES}, got '{status}'")
        self.status = status

    # ── Serialisation ────────────────────────────────────────────────

    def to_dict(self) -> dict:
        """Convert to a plain dict for JSON storage."""
        return {"name": self.name, "status": self.status}

    @classmethod
    def from_dict(cls, data: dict) -> "Ingredient":
        """Create an Ingredient from a dict loaded from JSON."""
        return cls(name=data["name"], status=data["status"])

    # ── Dunder helpers ───────────────────────────────────────────────

    def __repr__(self):
        return f"Ingredient({self.name!r}, {self.status!r})"

    def __eq__(self, other):
        """Two ingredients are equal when they share the same name."""
        if isinstance(other, Ingredient):
            return self.name == other.name
        return NotImplemented

    def __hash__(self):
        return hash(self.name)


# ── Fridge ───────────────────────────────────────────────────────────────

class Fridge:
    """Manages an ordered collection of Ingredient objects.

    The fridge prevents duplicates (by name) and provides convenience
    methods for filtering by status, getting the most urgent item, etc.
    """

    def __init__(self):
        self.ingredients: list[Ingredient] = []

    # ── CRUD operations ──────────────────────────────────────────────

    def add(self, ingredient: Ingredient) -> bool:
        """Add an ingredient.  Returns False if it already exists."""
        if any(i.name == ingredient.name for i in self.ingredients):
            return False
        self.ingredients.append(ingredient)
        return True

    def remove(self, name: str) -> bool:
        """Remove an ingredient by name.  Returns False if not found."""
        name = name.lower().strip()
        for idx, ing in enumerate(self.ingredients):
            if ing.name == name:
                self.ingredients.pop(idx)
                return True
        return False

    def change_status(self, name: str, new_status: str) -> bool:
        """Update an ingredient's status.  Returns False if not found."""
        name = name.lower().strip()
        if new_status not in VALID_STATUSES:
            raise ValueError(f"Status must be one of {VALID_STATUSES}, got '{new_status}'")
        for ing in self.ingredients:
            if ing.name == name:
                ing.status = new_status
                return True
        return False

    # ── Query helpers ────────────────────────────────────────────────

    def get_by_status(self, *statuses: str) -> list[Ingredient]:
        """Return all ingredients whose status is in *statuses*."""
        return [i for i in self.ingredients if i.status in statuses]

    def get_names(self) -> set[str]:
        """Return a set of every ingredient name currently in the fridge."""
        return {i.name for i in self.ingredients}

    def get_most_urgent(self) -> Ingredient | None:
        """Return the single most urgent ingredient, or None if empty.

        Priority order: urgent > soon > fresh.
        """
        for status in ("urgent", "soon", "fresh"):
            matches = self.get_by_status(status)
            if matches:
                return matches[0]
        return None

    # ── Serialisation ────────────────────────────────────────────────

    def to_list(self) -> list[dict]:
        """Convert every ingredient to a dict (ready for JSON)."""
        return [i.to_dict() for i in self.ingredients]

    @classmethod
    def from_list(cls, data: list[dict]) -> "Fridge":
        """Rebuild a Fridge from a list of dicts loaded from JSON."""
        fridge = cls()
        for item in data:
            fridge.add(Ingredient.from_dict(item))
        return fridge

    # ── Dunder helpers ───────────────────────────────────────────────

    def __len__(self):
        return len(self.ingredients)

    def __repr__(self):
        return f"Fridge({self.ingredients!r})"
