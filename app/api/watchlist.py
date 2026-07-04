from fastapi import APIRouter, Query

from app.registry.index_registry import get_index_registry
from app.registry.watchlist_builder import get_watchlist_builder

router = APIRouter(prefix="/watchlist", tags=["watchlist"])


@router.get("/meta")
async def watchlist_meta():
    """Watchlist stats, unresolved symbols, and index load status."""
    builder = get_watchlist_builder()
    report = builder.report
    index_meta = get_index_registry().get_meta()

    if report is None:
        return {
            "status": "not_built",
            "index_sources": [m.__dict__ for m in index_meta],
        }

    return {
        "status": "ready",
        "built_at": report.built_at.isoformat() if report.built_at else None,
        "symbol_count": len(report.symbols),
        "refreshed_fyers_master": report.refreshed_fyers_master,
        "refreshed_index_csv": report.refreshed_index_csv,
        "indices": [
            {
                "index_id": s.index_id,
                "name": s.name,
                "expected": s.expected,
                "resolved": s.resolved,
                "unresolved_count": len(s.unresolved),
                "unresolved": [
                    {
                        "symbol": u.symbol,
                        "isin": u.isin,
                        "reason": u.reason.value,
                        "detail": u.detail,
                    }
                    for u in s.unresolved[:20]
                ],
            }
            for s in report.indices
        ],
        "index_sources": [
            {
                "index_id": m.index_id,
                "name": m.name,
                "constituent_count": m.constituent_count,
                "cache_file": m.cache_file,
                "fetched_at": m.fetched_at.isoformat() if m.fetched_at else None,
                "fetch_error": m.fetch_error,
            }
            for m in index_meta
        ],
    }


@router.get("/symbols")
async def watchlist_symbols(
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    """Paginated list of resolved Fyers symbols in the watchlist."""
    symbols = get_watchlist_builder().symbols
    page = symbols[offset : offset + limit]
    return {
        "total": len(symbols),
        "offset": offset,
        "limit": limit,
        "symbols": page,
    }


@router.post("/refresh")
async def refresh_watchlist(force: bool = Query(default=True)):
    """Re-run the full watchlist build + lazy refresh chain."""
    builder = get_watchlist_builder()
    if force:
        await get_index_registry().ensure_loaded(force=True)
    report = await builder.ensure_ready()
    return {
        "status": "refreshed",
        "symbol_count": len(report.symbols),
        "refreshed_fyers_master": report.refreshed_fyers_master,
        "refreshed_index_csv": report.refreshed_index_csv,
    }
