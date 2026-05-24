from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    app_name: str = Field(default="Demandas API", alias="APP_NAME")
    app_version: str = Field(default="1.0.0", alias="APP_VERSION")
    app_description: str = Field(
        default="API de integração para o sistema de demandas",
        alias="APP_DESCRIPTION"
    )
    debug: bool = Field(default=False, alias="DEBUG")

    database_url: str = Field(default="/home/augusto/Documents/conan_trabalho/demandas.db", alias="DATABASE_URL")

    # JWT
    jwt_secret_key: str = Field(
        default="troque-essa-chave-por-uma-segura-em-producao",
        alias="JWT_SECRET_KEY"
    )
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_expiration_days: int = Field(default=30, alias="JWT_EXPIRATION_DAYS")

    allowed_origins: str = Field(default="*", alias="ALLOWED_ORIGINS")

    @property
    def origins_list(self) -> list[str]:
        if self.allowed_origins == "*":
            return ["*"]
        return [o.strip() for o in self.allowed_origins.split(",")]

    model_config = {"env_file": ".env", "populate_by_name": True}


settings = Settings()
