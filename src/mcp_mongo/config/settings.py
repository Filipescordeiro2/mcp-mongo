"""
Settings — resolução de configuração em três camadas (prioridade decrescente):

  1. MONGODB_URI  (DSN completo, ex: mongodb://user:pass@host:27017/db)
  2. MONGODB_*    (vars individuais)
  3. valores padrão (localhost:27017/test)

Transporte MCP:
  MCP_TRANSPORT=stdio            → stdin/stdout  (Claude Code, Claude Desktop)
  MCP_TRANSPORT=sse              → HTTP SSE      (LangChain, LlamaIndex, agentes HTTP)
  MCP_TRANSPORT=streamable-http  → HTTP streaming (agentes modernos)
"""

from __future__ import annotations

from urllib.parse import quote_plus, urlparse

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

TRANSPORTS = {"stdio", "sse", "streamable-http"}


class DatabaseSettings(BaseSettings):
    # Aceita URI completo OU vars individuais
    mongodb_uri: str | None = Field(None, alias="MONGODB_URI")

    host: str = Field("localhost", alias="MONGODB_HOST")
    port: int = Field(27017, alias="MONGODB_PORT")
    db: str = Field("test", alias="MONGODB_DB")
    user: str = Field("", alias="MONGODB_USER")
    password: str = Field("", alias="MONGODB_PASSWORD")
    auth_source: str = Field("admin", alias="MONGODB_AUTH_SOURCE")

    min_pool_size: int = Field(2, alias="MONGODB_MIN_POOL_SIZE")
    max_pool_size: int = Field(10, alias="MONGODB_MAX_POOL_SIZE")
    # milliseconds
    server_selection_timeout: int = Field(5000, alias="MONGODB_SERVER_SELECTION_TIMEOUT")

    allowed_databases_raw: str = Field("", alias="MONGODB_ALLOWED_DATABASES")
    allow_writes: bool = Field(False, alias="MONGODB_ALLOW_WRITES")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        populate_by_name=True,
        extra="ignore",
    )

    @model_validator(mode="after")
    def _parse_mongodb_uri(self) -> "DatabaseSettings":
        """Se MONGODB_URI fornecida, extrai host/port/db/user/password dela."""
        if not self.mongodb_uri:
            return self
        parsed = urlparse(self.mongodb_uri)
        if parsed.hostname:
            self.host = parsed.hostname
        if parsed.port:
            self.port = parsed.port
        if parsed.path and parsed.path.lstrip("/"):
            self.db = parsed.path.lstrip("/")
        if parsed.username:
            self.user = parsed.username
        if parsed.password:
            self.password = parsed.password
        return self

    @property
    def allowed_databases(self) -> list[str]:
        return [s.strip() for s in self.allowed_databases_raw.split(",") if s.strip()]

    @property
    def uri(self) -> str:
        """URI sempre derivada dos campos resolvidos, incluindo authSource quando há credenciais."""
        if self.user and self.password:
            creds = f"{quote_plus(self.user)}:{quote_plus(self.password)}@"
            auth_param = f"?authSource={quote_plus(self.auth_source)}"
        else:
            creds = ""
            auth_param = ""
        return f"mongodb://{creds}{self.host}:{self.port}/{self.db}{auth_param}"

    @property
    def safe_uri(self) -> str:
        """URI sem password — seguro para logs."""
        if self.user:
            creds = f"{self.user}:***@"
        else:
            creds = ""
        return f"mongodb://{creds}{self.host}:{self.port}/{self.db}"


class ServerSettings(BaseSettings):
    name: str = Field("mongo-mcp", alias="MCP_SERVER_NAME")
    log_level: str = Field("INFO", alias="MCP_LOG_LEVEL")

    # Transporte: stdio | sse | streamable-http
    transport: str = Field("stdio", alias="MCP_TRANSPORT")

    # Usado apenas quando transport != stdio
    host: str = Field("0.0.0.0", alias="MCP_HOST")
    port: int = Field(8080, alias="MCP_PORT")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        populate_by_name=True,
        extra="ignore",
    )

    @model_validator(mode="after")
    def _validate_transport(self) -> "ServerSettings":
        if self.transport not in TRANSPORTS:
            raise ValueError(
                f"MCP_TRANSPORT='{self.transport}' inválido. "
                f"Opções: {', '.join(sorted(TRANSPORTS))}"
            )
        return self


class Settings(BaseSettings):
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    server: ServerSettings = Field(default_factory=ServerSettings)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reset_settings() -> None:
    """Limpa o singleton — útil em testes para trocar configuração."""
    global _settings
    _settings = None
