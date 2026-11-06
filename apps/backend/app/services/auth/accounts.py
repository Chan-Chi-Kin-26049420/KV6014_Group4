from fastapi import HTTPException, status
from fastapi_users import exceptions

from app.auth.manager import UserManager
from app.core.security import hash_session_token
from app.models.auth import User
from app.repositories.auth import sessions
from app.schemas.users import AccountUpdate, UserUpdate

# Update

async def update_my_account(
    user_manager: UserManager,
    *,
    user: User,
    token: str,
    data: AccountUpdate
) -> User:
    """ Change my own account; a new email or password needs the current password """

    changes = data.model_dump(exclude_unset = True, exclude = {"current_password"})

    if "email" in changes or "new_password" in changes:

        verified, _ = user_manager.password_helper.verify_and_update(data.current_password, user.hashed_password)

        if not verified:
            raise HTTPException(
                status_code = status.HTTP_400_BAD_REQUEST,
                detail = "Your current password is not right"
            )

    if "new_password" in changes:
        changes["password"] = changes.pop("new_password")

    # Unchanged values are left out, so saving the same email does not count as a change
    if changes.get("email") == user.email:
        changes.pop("email")

    if not changes:
        return user

    async with user_manager.connection.transaction():

        try:

            updated = await user_manager.update(UserUpdate(**changes), user, safe = True)

        except exceptions.UserAlreadyExists:

            raise HTTPException(
                status_code = status.HTTP_409_CONFLICT,
                detail = "Another account already uses this email"
            )

        except exceptions.InvalidPasswordException as error:

            raise HTTPException(
                status_code = 422,
                detail = error.reason
            )

        if "password" in changes:
            await sessions.revoke_other_sessions(
                user_manager.connection,
                user_id = user.user_id,
                keep_token_hash = hash_session_token(token)
            )

    return updated
