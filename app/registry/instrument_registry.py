import json
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path

import httpx
from loguru import logger

from app.config import get_settings
from app.domain.instrument import Instrument, InstrumentSegment
from app.registry.constants import SYMBOL_MASTER_URLS
from app.registry.parser import parse_symbol_master_payload


@dataclass
class SegmentMeta:
    segment: InstrumentSegment
    instrument_count: int
    source_last_update: date | None
    cache_file: str
    cache_downloaded_at: datetime | None
    refreshed_from_remote: bool = False


@dataclass
class RefreshReport:
    segments: list[SegmentMeta] = field(default_factory=list)
    total_instruments: int = 0


class InstrumentRegistry:
    """
    Downloads Fyers symbol master files, caches them locally, and exposes
    the full instrument universe for subscription/selection layers.
    """

    def __init__(
        self,
        cache_dir: Path,
        segments: list[InstrumentSegment],
        refresh_after_hours: int,
        min_refresh_hour_ist: int,
    ) -> None:
        self._cache_dir = cache_dir
        self._segments = segments
        self._refresh_after_hours = refresh_after_hours
        self._min_refresh_hour_ist = min_refresh_hour_ist
        self._instruments: dict[str, Instrument] = {}
        self._by_isin: dict[str, Instrument] = {}
        self._by_segment: dict[InstrumentSegment, list[str]] = {
            seg: [] for seg in segments
        }
        self._meta: dict[InstrumentSegment, SegmentMeta] = {}

    @property
    def instruments(self) -> dict[str, Instrument]:
        return self._instruments

    def get_symbols(self, segments: list[InstrumentSegment] | None = None) -> list[str]:
        segments = segments or self._segments
        symbols: list[str] = []
        for segment in segments:
            symbols.extend(self._by_segment.get(segment, []))
        return symbols

    def list_instruments(
        self,
        segment: InstrumentSegment | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Instrument]:
        if segment is None:
            items = list(self._instruments.values())
        else:
            items = [
                self._instruments[sym]
                for sym in self._by_segment.get(segment, [])
                if sym in self._instruments
            ]
        return items[offset : offset + limit]

    def get_instrument(self, symbol: str) -> Instrument | None:
        return self._instruments.get(symbol)

    def get_by_isin(self, isin: str) -> Instrument | None:
        return self._by_isin.get(isin.upper())

    def get_meta(self) -> list[SegmentMeta]:
        return [self._meta[seg] for seg in self._segments if seg in self._meta]

    async def ensure_fresh(self, force: bool = False) -> RefreshReport:
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        report = RefreshReport()

        for segment in self._segments:
            meta = await self._refresh_segment(segment, force=force)
            report.segments.append(meta)
            report.total_instruments += meta.instrument_count

        logger.info(
            "Instrument registry ready | {} instruments across {} segment(s)",
            report.total_instruments,
            len(report.segments),
        )
        return report

    async def _refresh_segment(
        self,
        segment: InstrumentSegment,
        force: bool,
    ) -> SegmentMeta:
        cache_path = self._cache_path(segment)
        refreshed_from_remote = False

        if force or self._needs_refresh(cache_path):
            logger.info("Downloading Fyers symbol master for {}", segment.value)
            await self._download(segment, cache_path)
            refreshed_from_remote = True
        else:
            logger.info("Using cached symbol master for {}", segment.value)

        instruments = self._load_from_cache(cache_path, segment)
        self._replace_segment(segment, instruments)

        source_last_update = self._latest_source_update(instruments)
        downloaded_at = (
            datetime.utcfromtimestamp(cache_path.stat().st_mtime)
            if cache_path.exists()
            else None
        )

        meta = SegmentMeta(
            segment=segment,
            instrument_count=len(instruments),
            source_last_update=source_last_update,
            cache_file=str(cache_path),
            cache_downloaded_at=downloaded_at,
            refreshed_from_remote=refreshed_from_remote,
        )
        self._meta[segment] = meta
        return meta

    def _cache_path(self, segment: InstrumentSegment) -> Path:
        return self._cache_dir / f"{segment.value}_sym_master.json"

    def _needs_refresh(self, cache_path: Path) -> bool:
        if not cache_path.exists():
            return True

        age = datetime.utcnow() - datetime.utcfromtimestamp(cache_path.stat().st_mtime)
        if age > timedelta(hours=self._refresh_after_hours):
            return True

        # If cache is from a previous calendar day and we're past the
        # configured IST refresh window, fetch again before trading.
        if self._is_past_refresh_window_ist() and self._cache_is_before_today_ist(cache_path):
            return True

        return False

    def _is_past_refresh_window_ist(self) -> bool:
        ist_now = datetime.utcnow() + timedelta(hours=5, minutes=30)
        return ist_now.hour >= self._min_refresh_hour_ist

    def _cache_is_before_today_ist(self, cache_path: Path) -> bool:
        ist_now = datetime.utcnow() + timedelta(hours=5, minutes=30)
        cache_ist = datetime.utcfromtimestamp(cache_path.stat().st_mtime) + timedelta(
            hours=5, minutes=30
        )
        return cache_ist.date() < ist_now.date()

    async def _download(self, segment: InstrumentSegment, cache_path: Path) -> None:
        url = SYMBOL_MASTER_URLS[segment]
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            cache_path.write_bytes(response.content)

    def _load_from_cache(
        self,
        cache_path: Path,
        segment: InstrumentSegment,
    ) -> list[Instrument]:
        payload = json.loads(cache_path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError(f"Unexpected symbol master format for {segment.value}")
        return parse_symbol_master_payload(payload, segment)

    def _replace_segment(
        self,
        segment: InstrumentSegment,
        instruments: list[Instrument],
    ) -> None:
        for old_symbol in self._by_segment.get(segment, []):
            old = self._instruments.pop(old_symbol, None)
            if old and old.isin:
                self._by_isin.pop(old.isin.upper(), None)

        symbols: list[str] = []
        for instrument in instruments:
            self._instruments[instrument.symbol] = instrument
            if instrument.isin:
                self._by_isin[instrument.isin.upper()] = instrument
            symbols.append(instrument.symbol)
        self._by_segment[segment] = symbols

    @staticmethod
    def _latest_source_update(instruments: list[Instrument]) -> date | None:
        updates = [i.last_update for i in instruments if i.last_update is not None]
        return max(updates) if updates else None


@lru_cache
def get_instrument_registry() -> InstrumentRegistry:
    settings = get_settings()
    segments = [
        InstrumentSegment(s.strip())
        for s in settings.instrument_segments.split(",")
        if s.strip()
    ]
    return InstrumentRegistry(
        cache_dir=Path(settings.instrument_cache_dir),
        segments=segments,
        refresh_after_hours=settings.instrument_refresh_after_hours,
        min_refresh_hour_ist=settings.instrument_min_refresh_hour_ist,
    )
