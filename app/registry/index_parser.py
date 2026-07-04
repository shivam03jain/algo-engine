import csv
import io

from app.domain.index_constituent import IndexConstituent


def _normalize_header(name: str) -> str:
    return name.strip().lower().replace(" ", "_")


def parse_index_csv(content: str) -> list[IndexConstituent]:
    """
    Parse NSE/BSE index CSV files.

    NSE format: Company Name, Industry, Symbol, Series, ISIN Code
    BSE format varies; we accept Symbol + ISIN columns when present.
    """
    reader = csv.DictReader(io.StringIO(content))
    if reader.fieldnames is None:
        return []

    header_map = {_normalize_header(h): h for h in reader.fieldnames if h}

    symbol_key = header_map.get("symbol")
    if symbol_key is None:
        raise ValueError(f"CSV missing Symbol column. Headers: {reader.fieldnames}")

    isin_key = header_map.get("isin_code") or header_map.get("isin")
    name_key = header_map.get("company_name") or header_map.get("company")
    series_key = header_map.get("series")

    constituents: list[IndexConstituent] = []
    for row in reader:
        symbol = (row.get(symbol_key) or "").strip()
        if not symbol:
            continue

        constituents.append(
            IndexConstituent(
                symbol=symbol,
                isin=(row.get(isin_key) or "").strip() or None if isin_key else None,
                company_name=(row.get(name_key) or "").strip() or None if name_key else None,
                series=(row.get(series_key) or "EQ").strip() if series_key else "EQ",
            )
        )
    return constituents
