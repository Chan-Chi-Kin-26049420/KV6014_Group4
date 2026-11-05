from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Diet = Literal["VEGETARIAN", "VEGAN", "WEIGHT_LOSS", "DIGEST_FRIENDLY", "LOW_SUGAR", "LOW_SALT"]

PreferenceFoodName = Annotated[
    str,
    StringConstraints(
        strip_whitespace = True,
        min_length = 1,
        max_length = 60
    )
]

def unique_names(names: list[str]) -> list[str]:
    """ Keep the first of names that differ only in case """

    seen = set()
    result = []

    for name in names:

        if name.casefold() not in seen:
            seen.add(name.casefold())
            result.append(name)

    return result

# Update

class FoodPreferencesUpdate(BaseModel):
    """ Request: Replace my food preferences and choose which of my households can see them """

    model_config = ConfigDict(extra = "forbid", str_strip_whitespace = True)

    diets: list[Diet] = Field(default_factory = list, max_length = 6)
    allergies: list[PreferenceFoodName] = Field(default_factory = list, max_length = 20)
    avoids: list[PreferenceFoodName] = Field(default_factory = list, max_length = 30)
    notes: str | None = Field(default = None, max_length = 200)
    shared_household_ids: list[UUID] = Field(default_factory = list, max_length = 50)

    @model_validator(mode = "after")
    def tidy_lists(self) -> Self:

        # A food listed as an allergy does not also need avoiding
        allergies = {name.casefold() for name in self.allergies}
        self.diets = list(dict.fromkeys(self.diets))
        self.allergies = unique_names(self.allergies)
        self.avoids = [name for name in unique_names(self.avoids) if name.casefold() not in allergies]
        self.notes = self.notes or None
        self.shared_household_ids = list(dict.fromkeys(self.shared_household_ids))

        return self

# Read

class FoodPreferencesResponse(BaseModel):
    """ Response: My food preferences and the households that can see them """

    diets: list[Diet]
    allergies: list[str]
    avoids: list[str]
    notes: str | None
    shared_household_ids: list[UUID]

class MemberFoodPreferencesResponse(BaseModel):
    """ Response: The food preferences a member shares with this household """

    user_id: UUID
    user_name: str
    diets: list[Diet]
    allergies: list[str]
    avoids: list[str]
    notes: str | None
