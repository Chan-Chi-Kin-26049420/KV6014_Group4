from decimal import Decimal

from app.services.meals.recipe_ideas import read_ideas

def idea(name: str, ingredients: list[dict]) -> dict:

    return {"name": name, "instructions": "Cook.", "servings": 2, "reason": "Uses rice", "ingredients": ingredients}

# Read

def test_one_bad_idea_does_not_lose_the_others():
    """
    Test
    1. An idea that breaks the rules is left out, and the others are kept
    2. Amounts are rounded to the two decimal places recipes keep
    """

    ideas = read_ideas({"ideas": [
        idea("Fried rice", [{"name": "Rice", "quantity": 0.333, "unit": "kg"}]),
        idea("Nothing in it", [])
    ]})

    assert [item.name for item in ideas.ideas] == ["Fried rice"]
    assert ideas.ideas[0].ingredients[0].quantity == Decimal("0.33")
