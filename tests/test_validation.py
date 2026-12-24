from dataclasses import replace
from ipaddress import IPv4Network

import pytest

from europa.models import TopologyConfig
from europa.validation import ConfigurationError, validate_config


@pytest.fixture
def valid_config():
    return TopologyConfig(
        parent_cidr="10.0.0.0/16",
        subnet_prefix=24,
        epoch=1,
        roles=("web", "application", "database"),
    )


def test_valid_configuration(valid_config):
    result = validate_config(valid_config)

    assert result == IPv4Network("10.0.0.0/16")


@pytest.mark.parametrize(
    "cidr",
    [
        "999.0.0.0/16",
        "10.0.1.25/16",
        "2001:db8::/32",
    ],
)
def test_invalid_network(valid_config, cidr):
    config = replace(valid_config, parent_cidr=cidr)

    with pytest.raises(ConfigurationError):
        validate_config(config)


@pytest.mark.parametrize("prefix", [8, 33, True, "24"])
def test_invalid_prefix(valid_config, prefix):
    config = replace(valid_config, subnet_prefix=prefix)

    with pytest.raises(ConfigurationError):
        validate_config(config)


@pytest.mark.parametrize("epoch", [-1, True, "1"])
def test_invalid_epoch(valid_config, epoch):
    config = replace(valid_config, epoch=epoch)

    with pytest.raises(ConfigurationError):
        validate_config(config)


@pytest.mark.parametrize(
    "roles",
    [
        (),
        ("web", "web"),
        ("",),
        ("   ",),
        (123,),
        ["web"],
    ],
)
def test_invalid_roles(valid_config, roles):
    config = replace(valid_config, roles=roles)

    with pytest.raises(ConfigurationError):
        validate_config(config)


def test_insufficient_capacity(valid_config):
    config = replace(
        valid_config,
        parent_cidr="10.0.0.0/24",
        subnet_prefix=25,
    )

    with pytest.raises(ConfigurationError):
        validate_config(config)


def test_exact_capacity(valid_config):
    config = replace(
        valid_config,
        parent_cidr="10.0.0.0/24",
        subnet_prefix=25,
        roles=("web", "database"),
    )

    assert validate_config(config) == IPv4Network("10.0.0.0/24")


def test_invalid_config_type():
    with pytest.raises(ConfigurationError):
        validate_config(None)


def test_invalid_cidr_type(valid_config):
    config = replace(valid_config, parent_cidr=None)

    with pytest.raises(ConfigurationError):
        validate_config(config)
