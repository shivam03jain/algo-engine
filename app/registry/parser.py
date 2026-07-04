from datetime import date, datetime

from app.domain.instrument import Instrument, InstrumentSegment


def parse_instrument(symbol: str, raw: dict, segment: InstrumentSegment) -> Instrument:
    """Map one Fyers symbol master entry to our Instrument model."""
    last_update_raw = raw.get("lastUpdate")
    last_update = None
    if last_update_raw:
        try:
            last_update = date.fromisoformat(str(last_update_raw))
        except ValueError:
            last_update = None

    expiry_raw = raw.get("expiryDate")
    expiry_timestamp = None
    if expiry_raw not in (None, "", "0"):
        try:
            expiry_timestamp = int(expiry_raw)
        except (TypeError, ValueError):
            expiry_timestamp = None

    strike = raw.get("strikePrice")
    strike_price = None if strike in (None, -1, -1.0) else float(strike)

    opt_type = raw.get("optType")
    option_type = None if opt_type in (None, "XX") else str(opt_type)

    return Instrument(
        symbol=raw.get("symTicker") or symbol,
        name=raw.get("symbolDesc") or raw.get("symDetails") or symbol,
        segment=segment,
        underlying=raw.get("underSym") or None,
        expiry_timestamp=expiry_timestamp,
        option_type=option_type,
        strike_price=strike_price,
        lot_size=int(raw.get("minLotSize") or 1),
        tick_size=float(raw.get("tickSize") or 0.01),
        isin=raw.get("isin") or None,
        trade_status=int(raw.get("tradeStatus") or 0),
        last_update=last_update,
        exchange_name=raw.get("exchangeName"),
    )


def parse_symbol_master_payload(
    payload: dict,
    segment: InstrumentSegment,
) -> list[Instrument]:
    instruments: list[Instrument] = []
    for symbol, raw in payload.items():
        if not isinstance(raw, dict):
            continue
        if int(raw.get("tradeStatus") or 0) != 1:
            continue
        instruments.append(parse_instrument(symbol, raw, segment))
    return instruments
