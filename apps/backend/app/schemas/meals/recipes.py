from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

# Create

class RecipeCreate(BaseModel):
    """ Request: Create recipe """

    model_config = ConfigDict(extra = "forbid")

    name: str = Field(min_length = 1, max_length = 200)
    instructions: str = Field(min_length = 1)
    servings: int = Field(gt = 0)
    source_type: str = Field(min_length = 1)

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
