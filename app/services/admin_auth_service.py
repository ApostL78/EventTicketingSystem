from app.core.exceptions import InvalidCredentialsError
from app.core.security import create_access_token, verify_password
from app.repositories.admin_repository import AdminRepository
from app.schemas.auth_schema import TokenResponse


_DUMMY_HASH = "$2b$12$bQBdjToWcg.VsP5rz6HGu.6wVSIr9EWsRvr1JTGYtyWpizCZegTQC"


class AdminAuthService:
    def __init__(self, repo: AdminRepository) -> None:
        self.repo = repo

    async def authenticate(self, username: str, password: str) -> TokenResponse:
        user = await self.repo.get_by_username(username)
        if user is None:
            verify_password(password, _DUMMY_HASH)
            raise InvalidCredentialsError()
        if not verify_password(password, user.hashed_password) or not user.is_active:
            raise InvalidCredentialsError()
        token = create_access_token({"sub": user.username, "scope": "admin"})
        return TokenResponse(access_token=token)
