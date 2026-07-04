from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from functools import lru_cache
import json
from pathlib import Path

from loguru import logger

from app.config import get_settings
from app.domain.index_constituent import IndexConstituent
from app.domain.instrument import Instrument, InstrumentSegment
from app.registry.index_constants import INDEX_DEFINITIONS
from app.registry.index_registry import IndexConstituentRegistry, get_index_registry
from app.registry.instrument_registry import InstrumentRegistry, get_instrument_registry


class UnresolvedReason(str, Enum):
    NOT_IN_FYERS_MASTER = "not_in_fyers_master"
    INACTIVE = "inactive"
    MAPPING_FAILED = "mapping_failed"


@dataclass
class UnresolvedConstituent:
    index_id: str
    symbol: str
    isin: str | None
    reason: UnresolvedReason
    detail: str


@dataclass
class IndexWatchlistStats:
    index_id: str
    name: str
    expected: int
    resolved: int
    unresolved: list[UnresolvedConstituent] = field(default_factory=list)


@dataclass
class WatchlistReport:
    symbols: list[str] = field(default_factory=list)
    indices: list[IndexWatchlistStats] = field(default_factory=list)
    refreshed_fyers_master: bool = False
    refreshed_index_csv: bool = False
    built_at: datetime | None = None


class WatchlistBuilder:
    """
    Maps index constituents to Fyers tradable symbols.

    Refresh chain when mapping is incomplete:
      1. Re-download Fyers symbol master
      2. Re-download index CSV files
      3. Log remaining unresolved symbols
    """

    def __init__(
        self,
        index_registry: IndexConstituentRegistry,
        instrument_registry: InstrumentRegistry,
        cache_dir: Path,
        mapping_segments: list[InstrumentSegment],
    ) -> None:
        self._index_registry = index_registry
        self._instrument_registry = instrument_registry
        self._cache_dir = cache_dir
        self._mapping_segments = mapping_segments
        self._symbols: list[str] = []
        self._report: WatchlistReport | None = None

    @property
    def symbols(self) -> list[str]:
        return self._symbols

    @property
    def report(self) -> WatchlistReport | None:
        return self._report

    async def ensure_ready(self) -> WatchlistReport:
        self._cache_dir.mkdir(parents=True, exist_ok=True)

        await self._index_registry.ensure_loaded(force=False)
        report = self._build_mapping()

        if self._needs_refresh(report):
            logger.info("Watchlist incomplete — refreshing Fyers symbol master")
            await self._instrument_registry.ensure_fresh(force=True)
            report.refreshed_fyers_master = True
            report = self._build_mapping()

        if self._needs_refresh(report):
            logger.info("Watchlist still incomplete — refreshing index CSV files")
            await self._index_registry.ensure_loaded(force=True)
            report.refreshed_index_csv = True
            report = self._build_mapping()

        report.built_at = datetime.utcnow()
        self._symbols = report.symbols
        self._report = report
        self._persist(report)

        logger.info(
            "Watchlist ready | {} tradable symbols | unresolved={}",
            len(report.symbols),
            sum(len(i.unresolved) for i in report.indices),
        )
        return report

    def _build_mapping(self) -> WatchlistReport:
        report = WatchlistReport()
        seen: set[str] = set()

        for meta in self._index_registry.get_meta():
            index_id = meta.index_id
            definition = INDEX_DEFINITIONS.get(index_id)
            if definition is None:
                continue

            constituents = self._index_registry.get_constituents(index_id)
            if not constituents:
                logger.warning(
                    "Index {} has no constituents loaded — skipping in watchlist",
                    index_id,
                )
                continue

            stats = IndexWatchlistStats(
                index_id=index_id,
                name=definition.name,
                expected=definition.expected_count,
                resolved=0,
            )

            for row in constituents:
                instrument = self._resolve_instrument(definition.exchange_prefix, row)
                if instrument is None:
                    stats.unresolved.append(
                        UnresolvedConstituent(
                            index_id=index_id,
                            symbol=row.symbol,
                            isin=row.isin,
                            reason=UnresolvedReason.NOT_IN_FYERS_MASTER,
                            detail=f"No Fyers symbol for {definition.exchange_prefix}:{row.symbol}",
                        )
                    )
                    continue

                if instrument.trade_status != 1:
                    stats.unresolved.append(
                        UnresolvedConstituent(
                            index_id=index_id,
                            symbol=row.symbol,
                            isin=row.isin,
                            reason=UnresolvedReason.INACTIVE,
                            detail=f"Inactive instrument {instrument.symbol}",
                        )
                    )
                    continue

                stats.resolved += 1
                if instrument.symbol not in seen:
                    seen.add(instrument.symbol)
                    report.symbols.append(instrument.symbol)

            report.indices.append(stats)

        return report

    def _resolve_instrument(
        self,
        exchange_prefix: str,
        row: IndexConstituent,
    ) -> Instrument | None:
        series = row.series or "EQ"
        direct = f"{exchange_prefix}:{row.symbol}-{series}"
        instrument = self._instrument_registry.get_instrument(direct)
        if instrument is not None:
            return instrument

        if row.isin:
            instrument = self._instrument_registry.get_by_isin(row.isin)
            if instrument is not None:
                return instrument

        return None

    def _needs_refresh(self, report: WatchlistReport) -> bool:
        for stats in report.indices:
            definition = INDEX_DEFINITIONS.get(stats.index_id)
            if definition is None:
                continue

            if stats.unresolved:
                return True

            min_ok = definition.expected_count - definition.count_tolerance
            if stats.resolved < min_ok:
                logger.warning(
                    "Index {} resolved count {} below threshold {}",
                    stats.index_id,
                    stats.resolved,
                    min_ok,
                )
                return True
        return False

    def _persist(self, report: WatchlistReport) -> None:
        payload = {
            "built_at": report.built_at.isoformat() if report.built_at else None,
            "symbol_count": len(report.symbols),
            "symbols": report.symbols,
            "refreshed_fyers_master": report.refreshed_fyers_master,
            "refreshed_index_csv": report.refreshed_index_csv,
            "indices": [
                {
                    "index_id": s.index_id,
                    "name": s.name,
                    "expected": s.expected,
                    "resolved": s.resolved,
                    "unresolved": [
                        {
                            "symbol": u.symbol,
                            "isin": u.isin,
                            "reason": u.reason.value,
                            "detail": u.detail,
                        }
                        for u in s.unresolved
                    ],
                }
                for s in report.indices
            ],
        }
        path = self._cache_dir / "watchlist.json"
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


@lru_cache
def get_watchlist_builder() -> WatchlistBuilder:
    settings = get_settings()
    mapping_segments = [
        InstrumentSegment.NSE_CM,
        InstrumentSegment.BSE_CM,
    ]
    return WatchlistBuilder(
        index_registry=get_index_registry(),
        instrument_registry=get_instrument_registry(),
        cache_dir=Path(settings.index_cache_dir),
        mapping_segments=mapping_segments,
    )
