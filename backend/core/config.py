from pydantic_settings import BaseSettings, SettingsConfigDict


def _split(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


class Settings(BaseSettings):
    """Environment-based configuration."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    log_level: str = "INFO"
    allowed_origins: str = ""
    app_url: str = ""

    nominatim_base_url: str = "https://nominatim.openstreetmap.org"
    overpass_urls: str = (
        "https://overpass-api.de/api/interpreter,https://overpass.private.coffee/api/interpreter"
    )

    geocode_timeout_s: float = 8.0
    # Applies to each Overpass mirror. Two mirrors must fit in vercel.json's maxDuration.
    overpass_timeout_s: float = 12.0

    @property
    def cors_origins(self) -> list[str]:
        return _split(self.allowed_origins)

    @property
    def overpass_endpoints(self) -> list[str]:
        return _split(self.overpass_urls)

    @property
    def user_agent(self) -> str:
        suffix = f" (+{self.app_url})" if self.app_url else ""
        return f"NearbyMarketplace/1.0{suffix}"
