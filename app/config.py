from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # -----------------------------
    # Application
    # -----------------------------
    app_name: str = "Algo Engine"
    app_version: str = "0.1.0"
    env: str = "DEV"

    # -----------------------------
    # Logging
    # -----------------------------
    log_level: str = "INFO"
    log_dir: str = "logs"

    # -----------------------------
    # FYERS
    # -----------------------------
    fyers_app_id: str
    fyers_app_secret: str
    fyers_redirect_uri: str
    fyers_oauth_state: str = "algo-engine"
    fyers_token_file: str = ".data/fyers_token.json"
    fyers_generate_authcode_url: str = "https://api-t1.fyers.in/api/v3/generate-authcode"
    fyers_validate_authcode_url: str = "https://api-t1.fyers.in/api/v3/validate-authcode"

    # -----------------------------
    # Feed pipeline
    # -----------------------------
    feed_broker: str = "fyers"
    feed_symbol_source: str = "watchlist"  # watchlist | registry | config
    feed_symbols: str = "NSE:SBIN-EQ,NSE:RELIANCE-EQ"
    feed_tick_interval_seconds: float = 1.0
    feed_max_tick_symbols: int = 0  # Fyers WS tick cap; 0 = register all, stream none
    sma_period: int = 20
    candle_interval_seconds: int = 60

    # -----------------------------
    # Instrument registry (Fyers symbol master)
    # -----------------------------
    instrument_segments: str = "NSE_CM,NSE_FO"
    instrument_cache_dir: str = ".data/symbol_master"
    instrument_refresh_after_hours: int = 24
    instrument_min_refresh_hour_ist: int = 8

    # -----------------------------
    # Index watchlist (Nifty 500 + BSE 200)
    # -----------------------------
    index_universe: str = "nifty500,bse200"
    index_cache_dir: str = ".data/indices"
    nifty500_index_url: str = ""
    bse200_index_url: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """
    Returns a cached Settings instance.
    The .env file is loaded only once.
    """
    return Settings()


settings = get_settings()