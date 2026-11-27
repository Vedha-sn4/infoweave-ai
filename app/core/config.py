from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "InfoWeave AI"
    app_version: str = "0.1.0"
    database_url: str
    ollama_url: str = "http://localhost:11434/api/chat"
    ollama_model: str = "qwen2.5:1.5b"
    cors_origins: str = (
        "http://127.0.0.1:5500,"
        "http://localhost:5500"
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
