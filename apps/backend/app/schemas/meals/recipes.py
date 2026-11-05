from datetime import date, datetime
from decimal import Decimal
from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.food.types import FoodCategory, FoodName, FoodUnit

# Create

class RecipeIngredientCreate(BaseModel):
    """ Request: One ingredient of a recipe; a food not yet known is added to the household """

    model_config = ConfigDict(extra = "forbid", str_strip_whitespace = True)

    name: FoodName
    quantity: Decimal = Field(
        gt = 0,
        max_digits = 12,
        decimal_places = 2,
        allow_inf_nan = False
    )
    unit: FoodUnit
    category: FoodCategory | None = None

class RecipeCreate(BaseModel):
    """ Request: Create recipe """

    model_config = ConfigDict(extra = "forbid")

    name: str = Field(min_length = 1, max_length = 200)
    instructions: str = Field(min_length = 1)
    servings: int = Field(gt = 0)
    source_type: str = Field(min_length = 1)
    ingredients: list[RecipeIngredientCreate] = Field(default_factory = list, max_length = 30)

class RecipeIdeaRequest(BaseModel):
    """ Request: Ask AI Helper for recipes """

    model_config = ConfigDict(extra = "forbid", str_strip_whitespace = True)

    local_date: date
    meal_id: UUID | None = None
    goal: Literal["USE_UP_FOOD", "MEMBER_WISHES"] = "USE_UP_FOOD"
    request: str | None = Field(default = None, min_length = 1, max_length = 200)
    exclude: list[str] = Field(default_factory = list, max_length = 20)

    @model_validator(mode = "after")
    def check_what_to_suggest_for(self) -> Self:

        if self.goal == "MEMBER_WISHES" and self.meal_id is None:
            raise ValueError("Members' wishes are catered for one meal")

        if self.request is not None and self.meal_id is not None:
            raise ValueError("A request is for general recipes; a meal uses its members' wishes")

        return self

# Read

class RecipeResponse(BaseModel):
    """ Response: Recipe information """

    recipe_id: UUID
    household_id: UUID
    name: str
    instructions: str
    servings: int
    source_type: str
    created_at: datetime
    updated_at: datetime

class RecipeIngredientResponse(BaseModel):
    """ Response: An ingredient of a saved recipe """

    ingredient_id: UUID
    fooditem_id: UUID
    name: str
    quantity: Decimal
    unit: str

class RecipeDetailResponse(RecipeResponse):
    """ Response: Recipe with its ingredients """

    ingredients: list[RecipeIngredientResponse]

class IngredientMatch(BaseModel):
    """ Response: How much of one ingredient the unreserved food at home covers """

    name: str
    quantity: Decimal
    unit: str
    available: Decimal
    missing: Decimal

class RecipeMatchResponse(BaseModel):
    """ Response: A recipe and how well the unreserved food covers it """

    recipe_id: UUID | None
    name: str
    instructions: str
    servings: int
    source_type: Literal["USER", "AI"]
    reason: str | None = None
    ingredients: list[IngredientMatch]
    missing_count: int
    uses_first: list[str]
    # A new AI idea's ingredients as AI Helper gave them, sent back when the idea is kept; empty for a saved recipe
    ingredients_to_save: list[RecipeIngredientCreate] = Field(default_factory = list)
    # The meal's wishes this idea caters for
    caters_for: list[UUID] = Field(default_factory = list)
    # Food preferences of those eating: allergies confirmed absent, avoided foods it still has, diets AI Helper was asked to suit
    allergies_checked: list[str] = Field(default_factory = list)
    avoids_found: list[str] = Field(default_factory = list)
    diets_considered: list[str] = Field(default_factory = list)

class RecipeIdea(BaseModel):
    """ AI Helper's recipe idea, checked against the household's food before it is shown """

    model_config = ConfigDict(extra = "forbid", str_strip_whitespace = True)

    name: str = Field(min_length = 1, max_length = 200)
    instructions: str = Field(min_length = 1, max_length = 4000)
    servings: int = Field(ge = 1, le = 20)
    reason: str = Field(min_length = 1, max_length = 300)
    ingredients: list[RecipeIngredientCreate] = Field(min_length = 1, max_length = 15)
    wishes_met: list[int] = Field(default_factory = list, max_length = 20)

class RecipeIdeas(BaseModel):
    """ AI Helper's answer: up to three recipe ideas """

    model_config = ConfigDict(extra = "forbid")

    ideas: list[RecipeIdea] = Field(max_length = 3)

# Cook a recipe for a meal

class MealRecipeChoice(BaseModel):
    """ Request: Cook a saved recipe or a new idea for a planned meal, catering for any of its members' wishes """

    model_config = ConfigDict(extra = "forbid")

    local_date: date
    recipe_id: UUID | None = None
    recipe: RecipeCreate | None = None
    suggestion_ids: list[UUID] = Field(default_factory = list, max_length = 20)

    @model_validator(mode = "after")
    def require_one_recipe(self) -> Self:

        if (self.recipe_id is None) == (self.recipe is None):
            raise ValueError("Choose a saved recipe or give a new one")

        return self

class MealFromRecipe(BaseModel):
    """ Request: Plan a new meal from a saved recipe, reserving the food it needs """

    model_config = ConfigDict(extra = "forbid")

    meal_date: date
    local_date: date
    meal_type: Literal["BREAKFAST", "LUNCH", "DINNER", "SNACK"]
    recipe_id: UUID

class ReservedFood(BaseModel):
    """ Response: Food set aside for the planned meal """

    storage_id: UUID
    name: str
    quantity: Decimal
    unit: str

class MealPlanResponse(BaseModel):
    """ Response: The planned meal, the food reserved for it and what still needs buying """

    meal_id: UUID
    recipe_id: UUID
    reserved: list[ReservedFood]
    missing: list[IngredientMatch]
