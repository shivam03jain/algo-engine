from fastapi import APIRouter, HTTPException, Query

from app.domain.instrument import InstrumentSegment
from app.registry.constants import FYERS_SYMBOL_MASTER_NOTE
from app.registry.instrument_registry import get_instrument_registry

router = APIRouter(prefix="/instruments", tags=["instruments"])


@router.get("/meta")
async def instruments_meta():
    """Registry stats: segment counts, cache times, Fyers update guidance."""
    registry = get_instrument_registry()
    segments = []
    for meta in registry.get_meta():
        segments.append(
            {
                "segment": meta.segment.value,
                "instrument_count": meta.instrument_count,
                "source_last_update": (
                    meta.source_last_update.isoformat()
                    if meta.source_last_update
                    else None
                ),
                "cache_downloaded_at": (
                    meta.cache_downloaded_at.isoformat()
                    if meta.cache_downloaded_at
                    else None
                ),
                "cache_file": meta.cache_file,
                "refreshed_from_remote": meta.refreshed_from_remote,
            }
        )

    return {
        "total_instruments": sum(s["instrument_count"] for s in segments),
        "segments": segments,
        "fyers_update_note": FYERS_SYMBOL_MASTER_NOTE,
    }


@router.post("/refresh")
async def refresh_instruments(force: bool = Query(default=True)):
    """Force-download symbol master files from Fyers and reload registry."""
    registry = get_instrument_registry()
    report = await registry.ensure_fresh(force=force)
    return {
        "status": "refreshed",
        "total_instruments": report.total_instruments,
        "segments": [
            {
                "segment": meta.segment.value,
                "instrument_count": meta.instrument_count,
                "refreshed_from_remote": meta.refreshed_from_remote,
            }
            for meta in report.segments
        ],
    }


@router.get("")
async def list_instruments(
    segment: str | None = Query(default=None, description="e.g. NSE_CM, NSE_FO"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    """Paginated instrument list from the local registry cache."""
    registry = get_instrument_registry()
    segment_enum = None
    if segment is not None:
        try:
            segment_enum = InstrumentSegment(segment.upper())
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown segment '{segment}'. Use values like NSE_CM, NSE_FO.",
            ) from exc

    items = registry.list_instruments(segment=segment_enum, limit=limit, offset=offset)
    return {
        "segment": segment,
        "offset": offset,
        "limit": limit,
        "count": len(items),
        "instruments": [item.model_dump() for item in items],
    }
