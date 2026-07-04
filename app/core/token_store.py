import json
from pathlib import Path


class TokenStore:
    """
    Persist broker tokens to a JSON file on disk.

    A new FyersAuthProvider is created per request, so tokens must live
    outside instance memory to survive across HTTP calls.
    """

    def __init__(self, path: Path) -> None:
        self._path = path

    def save(self, data: dict) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(data, indent=2))

    def load(self) -> dict | None:
        if not self._path.exists():
            return None
        return json.loads(self._path.read_text())

    def clear(self) -> None:
        if self._path.exists():
            self._path.unlink()

    @property
    def access_token(self) -> str | None:
        data = self.load()
        if data is None:
            return None
        return data.get("access_token")
