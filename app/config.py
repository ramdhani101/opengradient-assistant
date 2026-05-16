from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    og_private_key: str | None = None
    memsync_api_key: str | None = None
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    demo_mode: bool = True

    @property
    def llm_configured(self) -> bool:
        return bool(self.og_private_key and self.og_private_key.strip())

    @property
    def memsync_configured(self) -> bool:
        return bool(self.memsync_api_key and self.memsync_api_key.strip())

    @property
    def effective_demo_mode(self) -> bool:
        if self.demo_mode:
            return True
        return not self.llm_configured and not self.memsync_configured


settings = Settings()
