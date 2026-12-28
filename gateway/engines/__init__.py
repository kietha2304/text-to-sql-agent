from gateway.config import Settings
from gateway.engines.base import Engine
from gateway.errors import ConfigError


def create_engine(settings: Settings) -> Engine:
    """To support another platform, add a module like starrocks.py and a case here."""
    match settings.engine:
        case "starrocks":
            from gateway.engines.starrocks import StarRocksEngine

            return StarRocksEngine.from_env(settings.timeout_seconds)
        case other:
            raise ConfigError(f"Unknown GATEWAY_ENGINE {other!r}. Use starrocks.")
