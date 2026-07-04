from app.domain.instrument import InstrumentSegment

# Public Fyers symbol master JSON URLs (no auth required).
SYMBOL_MASTER_URLS: dict[InstrumentSegment, str] = {
    InstrumentSegment.NSE_CM: "https://public.fyers.in/sym_details/NSE_CM_sym_master.json",
    InstrumentSegment.NSE_FO: "https://public.fyers.in/sym_details/NSE_FO_sym_master.json",
    InstrumentSegment.BSE_CM: "https://public.fyers.in/sym_details/BSE_CM_sym_master.json",
    InstrumentSegment.BSE_FO: "https://public.fyers.in/sym_details/BSE_FO_sym_master.json",
}

# Fyers does not publish an exact daily update time.
# Community guidance: files are refreshed at least once per day, usually
# before Indian market open (~8:00–9:00 AM IST). Each instrument also
# carries a `lastUpdate` field (YYYY-MM-DD) inside the JSON.
FYERS_SYMBOL_MASTER_NOTE = (
    "Fyers symbol master files are updated daily (typically before 9:15 AM IST). "
    "There is no public webhook; refresh from cache if older than configured hours "
    "or when instrument lastUpdate is before today's date."
)
