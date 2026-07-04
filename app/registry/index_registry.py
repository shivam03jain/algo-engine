import json
from dataclasses import dataclass, field
from datetime import datetime
from functools import lru_cache
from pathlib import Path

import httpx
from loguru import logger

from app.config import get_settings
from app.domain.index_constituent import IndexConstituent
from app.registry.index_constants import INDEX_DEFINITIONS, HTTP_HEADERS, IndexDefinition
from app.registry.index_parser import parse_index_csv


@dataclass
class IndexLoadMeta:
    index_id: str
    name: str
    constituent_count: int
    cache_file: str
    fetched_at: datetime | None
    refreshed_from_remote: bool = False
    fetch_error: str | None = None


@dataclass
class IndexLoadReport:
    indices: list[IndexLoadMeta] = field(default_factory=list)


class IndexConstituentRegistry:
    """Download, cache, and load official index constituent CSV files."""

    def __init__(self, cache_dir: Path, index_ids: list[str], url_overrides: dict[str, str]) -> None:
        self._cache_dir = cache_dir
        self._index_ids = index_ids
        self._url_overrides = url_overrides
        self._constituents: dict[str, list[IndexConstituent]] = {}
        self._meta: dict[str, IndexLoadMeta] = {}

    def get_constituents(self, index_id: str) -> list[IndexConstituent]:
        return self._constituents.get(index_id, [])

    def get_meta(self) -> list[IndexLoadMeta]:
        return [self._meta[i] for i in self._index_ids if i in self._meta]

    async def ensure_loaded(self, force: bool = False) -> IndexLoadReport:
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        report = IndexLoadReport()

        for index_id in self._index_ids:
            definition = INDEX_DEFINITIONS.get(index_id)
            if definition is None:
                logger.warning("Unknown index id configured: {}", index_id)
                continue
            meta = await self._load_index(definition, force=force)
            report.indices.append(meta)

        return report

    async def _load_index(self, definition: IndexDefinition, force: bool) -> IndexLoadMeta:
        cache_path = self._cache_path(definition)
        refreshed_from_remote = False
        fetch_error: str | None = None

        if force or not cache_path.exists():
            ok, err = await self._try_download(definition, cache_path)
            refreshed_from_remote = ok
            fetch_error = err

        if cache_path.exists():
            content = cache_path.read_text(encoding="utf-8-sig")
            try:
                self._constituents[definition.id] = parse_index_csv(content)
            except ValueError as exc:
                fetch_error = str(exc)
                self._constituents[definition.id] = []
        else:
            self._constituents[definition.id] = []
            if fetch_error is None:
                fetch_error = (
                    f"No cached file at {cache_path}. "
                    f"Set {definition.id.upper()}_INDEX_URL or place {definition.cache_filename} manually."
                )

        meta = IndexLoadMeta(
            index_id=definition.id,
            name=definition.name,
            constituent_count=len(self._constituents.get(definition.id, [])),
            cache_file=str(cache_path),
            fetched_at=(
                datetime.utcfromtimestamp(cache_path.stat().st_mtime)
                if cache_path.exists()
                else None
            ),
            refreshed_from_remote=refreshed_from_remote,
            fetch_error=fetch_error,
        )
        self._meta[definition.id] = meta

        if fetch_error:
            logger.warning("Index {}: {}", definition.id, fetch_error)
        else:
            logger.info(
                "Index {} loaded | {} constituents | cache={}",
                definition.id,
                meta.constituent_count,
                cache_path.name,
            )
        return meta

    def _cache_path(self, definition: IndexDefinition) -> Path:
        return self._cache_dir / definition.cache_filename

    def _resolve_url(self, definition: IndexDefinition) -> str | None:
        override = self._url_overrides.get(definition.id, "").strip()
        if override:
            return override
        return definition.url or None

    async def _try_download(self, definition: IndexDefinition, cache_path: Path) -> tuple[bool, str | None]:
        url = self._resolve_url(definition)
        if not url:
            return False, f"No download URL configured for {definition.id}"

        try:
            async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
                response = await client.get(url, headers=HTTP_HEADERS)
                response.raise_for_status()
                cache_path.write_bytes(response.content)
            return True, None
        except Exception as exc:
            return False, f"Download failed for {definition.id}: {exc}"


@lru_cache
def get_index_registry() -> IndexConstituentRegistry:
    settings = get_settings()
    index_ids = [i.strip().lower() for i in settings.index_universe.split(",") if i.strip()]
    url_overrides = {
        "nifty500": settings.nifty500_index_url,
        "bse200": settings.bse200_index_url,
    }
    return IndexConstituentRegistry(
        cache_dir=Path(settings.index_cache_dir),
        index_ids=index_ids,
        url_overrides=url_overrides,
    )
