class GatewayError(Exception):
    """A problem the model can read and fix. The message is sent to the model."""


class ConfigError(Exception):
    """The gateway is set up wrongly and must not start."""
