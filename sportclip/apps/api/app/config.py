from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="", extra="ignore")

    mongo_uri: str = "mongodb://mongo:27017"
    mongo_db: str = "sportclip"
    recordings_dir: str = "/recordings"
    clips_dir: str = "/clips"
    logo_path: str = "/app/assets/logo.png"
    hls_public_base: str = "http://127.0.0.1:8887"
    mtx_internal_base: str = "http://mediamtx:8888"
    clip_min_seconds: int = 15
    clip_max_seconds: int = 30
    buffer_seconds: int = 1800
    segment_seconds: float = 2.0
    dev_court_1_token: str = "dev-token-court-1"
    dev_court_2_token: str = "dev-token-court-2"
    dev_court_3_token: str = "dev-token-court-3"
    setup_token: str = "dev-setup-token"
    venue_name: str = "Bamito Club"
    srt_public_host: str = "192.168.110.114"
    srt_public_port: int = 8890
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    venue_open_hour: int = 6
    venue_close_hour: int = 23
    venue_timezone: str = "Asia/Ho_Chi_Minh"
    heartbeat_stale_seconds: int = 300
    admin_password: str = "sportclip"
    public_base: str = "http://192.168.110.114:8080"
    exe_dir: str = "/dist"
    peak_window_seconds: float = 0.25
    peak_merge_seconds: float = 8.0
    peak_after_seconds: float = 1.5
    peak_max_per_court: int = 12
    peak_floor_db: float = -40.0
    peak_percentile: float = 90.0
    peak_min_delta_db: float = 6.0
    peak_scan_batch: int = 12


settings = Settings()
