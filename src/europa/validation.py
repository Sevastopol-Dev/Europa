from ipaddress import IPv4Network

from europa.models import TopologyConfig


class ConfigurationError(ValueError):
    """Raised when an infrastructure configuration is invalid."""


def validate_config(config: TopologyConfig) -> IPv4Network:
    """Validate topology requirements and return the parsed network."""

    if not isinstance(config, TopologyConfig):
        raise ConfigurationError("Expected a TopologyConfig object.")

    if not isinstance(config.parent_cidr, str):
        raise ConfigurationError("Parent CIDR must be a string.")

    try:
        network = IPv4Network(config.parent_cidr, strict=True)
    except ValueError as exc:
        raise ConfigurationError("Invalid parent IPv4 network.") from exc

    if type(config.subnet_prefix) is not int:
        raise ConfigurationError("Subnet prefix must be an integer.")

    if not network.prefixlen <= config.subnet_prefix <= 32:
        raise ConfigurationError("Subnet prefix is outside valid bounds.")

    if type(config.epoch) is not int or config.epoch < 0:
        raise ConfigurationError("Epoch must be a non-negative integer.")

    if not isinstance(config.roles, tuple) or not config.roles:
        raise ConfigurationError("At least one role is required.")

    for role in config.roles:
        if not isinstance(role, str) or not role.strip():
            raise ConfigurationError("Roles must be non-empty strings.")

    if len(set(config.roles)) != len(config.roles):
        raise ConfigurationError("Duplicate roles are not permitted.")

    capacity = 2 ** (config.subnet_prefix - network.prefixlen)

    if len(config.roles) > capacity:
        raise ConfigurationError("Insufficient subnet capacity.")

    return network
