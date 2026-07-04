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