from abc import ABC, abstractmethod
from collections.abc import Mapping


class AuthProvider(ABC):

    @abstractmethod
    def get_login_url(self) -> str:
        pass

    @abstractmethod
    def extract_auth_code(self, query_params: Mapping[str, str]) -> str | None:
        """
        Extract the OAuth authorization code from callback query parameters.

        Each broker uses different param names (e.g. Fyers: auth_code, others: code).
        """
        pass

    @abstractmethod
    async def generate_access_token(self, auth_code: str) -> dict:
        pass

    @property
    @abstractmethod
    def authenticated(self) -> bool:
        pass

    @abstractmethod
    async def logout(self) -> None:
        pass
