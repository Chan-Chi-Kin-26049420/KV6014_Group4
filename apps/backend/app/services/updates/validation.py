from fastapi import HTTPException

# Read

def validate_update_actions(changes: list) -> None:

    for change in changes:

        if change.action == "add_meal" and change.meal.recipe_id is not None:
            raise HTTPException(
                status_code = 422,
                detail = "Assign recipes through the meal form."
            )
