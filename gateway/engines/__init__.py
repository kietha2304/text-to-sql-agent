from gateway.config import Settings
from gateway.engines.base import Engine
from gateway.errors import ConfigError


def create_engine(settings: Settings) -> Engine:
    """To support another platform, add a module like clickhouse.py and a case here."""
    match settings.engine:
        case "clickhouse":
            from gateway.engines.clickhouse import ClickHouseEngine

            return ClickHouseEngine.from_env(settings.timeout_seconds)
        case other:
            raise ConfigError(f"Unknown GATEWAY_ENGINE {other!r}. Use clickhouse.")
