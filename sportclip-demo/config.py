from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "SportClip"
    venue_name: str = "Bamito Club"
    secret_key: str = "bamito-sportclip-dev-change-me"
    admin_password: str = "sportclip"
    dvr_max_seconds: int = 1800
    session_minutes: int = 90
    recordings_dir: str = "recordings"

    class Config:
        env_prefix = "SPORTCLIP_"


settings = Settings()
