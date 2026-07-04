from dataclasses import dataclass

from app.domain.instrument import InstrumentSegment


@dataclass(frozen=True)
class IndexDefinition:
    """Metadata for an official index constituent list."""

    id: str
    name: str
    url: str
    expected_count: int
    count_tolerance: int
    exchange_prefix: str  # NSE or BSE
    segment: InstrumentSegment
    cache_filename: str


# NSE archive URL is stable and returns CSV with User-Agent header.
NIFTY500_INDEX = IndexDefinition(
    id="nifty500",
    name="Nifty 500",
    url="https://nsearchives.nseindia.com/content/indices/ind_nifty500list.csv",
    expected_count=500,
    count_tolerance=5,
    exchange_prefix="NSE",
    segment=InstrumentSegment.NSE_CM,
    cache_filename="nifty500.csv",
)

# BSE does not expose a reliable public CSV URL. Place bse200.csv manually in
# the index cache dir, or set BSE200_INDEX_URL in .env when you have a source.
BSE200_INDEX = IndexDefinition(
    id="bse200",
    name="BSE 200",
    url="",
    expected_count=200,
    count_tolerance=5,
    exchange_prefix="BSE",
    segment=InstrumentSegment.BSE_CM,
    cache_filename="bse200.csv",
)

INDEX_DEFINITIONS: dict[str, IndexDefinition] = {
    NIFTY500_INDEX.id: NIFTY500_INDEX,
    BSE200_INDEX.id: BSE200_INDEX,
}

HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/csv,text/plain,*/*",
}
