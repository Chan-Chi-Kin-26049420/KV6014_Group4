from dataclasses import dataclass, field
from uuid import UUID

from asyncpg import Connection

@dataclass(frozen = True, slots = True)
class HouseholdAccess:

    connection: Connection = field(repr = False)
    household_id: UUID
    user_id: UUID
    role: str
