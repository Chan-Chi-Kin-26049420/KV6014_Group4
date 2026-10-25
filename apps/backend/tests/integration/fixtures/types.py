from dataclasses import dataclass, field
from uuid import UUID

@dataclass(frozen = True, slots = True)
class AuthenticatedUser:

    user_id: UUID
    token: str = field(repr = False)

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}
