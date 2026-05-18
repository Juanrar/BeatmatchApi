from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    acr_access_key: str
    acr_access_secret: str
    acr_requrl: str
    ffmpeg_bin: str = "ffmpeg"

    model_config = {"env_file": ".env", "case_sensitive": False}


settings = Settings()
