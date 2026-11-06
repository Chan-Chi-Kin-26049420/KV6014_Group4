from typing import Annotated, Literal

from pydantic import StringConstraints

FoodName = Annotated[
    str,
    StringConstraints(
        strip_whitespace = True,
        min_length = 1,
        max_length = 100
    )
]

FoodCategory = Annotated[
    str,
    StringConstraints(
        strip_whitespace = True,
        min_length = 1,
        max_length = 50
    )
]

FoodUnit = Annotated[
    str,
    StringConstraints(
        strip_whitespace = True,
        min_length = 1,
        max_length = 20
    )
]

StorageLocation = Annotated[
    str,
    StringConstraints(
        strip_whitespace = True,
        min_length = 1,
        max_length = 100
    )
]

FoodState = Literal["RAW", "COOKED"]

StorageStatus = Literal["AVAILABLE", "CONSUMED", "DISCARDED"]

FoodHistoryEventType = Literal[
    "CREATED",
    "UPDATED",
    "CONSUMED",
    "DISCARDED",
    "CONVERTED"
]
