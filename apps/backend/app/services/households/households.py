from uuid import UUID

from fastapi import HTTPException

from asyncpg import Connection, Record

from app.repositories.households import households, memberships

# Create

async def create_household(
    connection: Connection,
    *,
    user_id: UUID,
    display_name: str
) -> Record:

    async with connection.transaction():

        household = await households.create_household(
            connection,
            display_name
        )

        await memberships.create_membership(
            connection,
            household_id = household["household_id"],
            user_id = user_id,
            role = "OWNER"
        )

    return household

# Update

async def update_household_display_name(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    display_name: str
) -> Record:

    # Get household and check if user has permission to edit the display name

    household = await households.get_household_by_id(
        connection,
        household_id
    )

    if household is None:
        raise HTTPException(
            status_code = 404,
            detail = "Household not found"
        )

    membership = await memberships.get_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    if (membership is None
        or membership["status"] != "ACTIVE"
        or membership["role"] != "OWNER"
    ):
        raise HTTPException(
            status_code = 403,
            detail = "Only active household owners can update the household"
        )
        
    # Update household display name

    updated_household = await households.update_household_display_name(
        connection,
        household_id = household_id,
        display_name = display_name
    )

    if updated_household is None:
        raise HTTPException(
            status_code = 404,
            detail = "Household not found"
        )

    return updated_household
