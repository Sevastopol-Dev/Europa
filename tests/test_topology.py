from dataclasses import replace
from ipaddress import IPv4Network
from itertools import combinations

import pytest

from europa.models import TopologyConfig, TopologySnapshot
from europa.topology import generate_topology, subnet_at_index
from europa.validation import ConfigurationError


@pytest.fixture
def config():
    return TopologyConfig(
        parent_cidr="10.0.0.0/16",
        subnet_prefix=24,
        epoch=1,
        roles=("web", "application", "database"),
    )


@pytest.mark.parametrize(
    "index, expected",
    [
        (0, "10.0.0.0/24"),
        (1, "10.0.1.0/24"),
        (42, "10.0.42.0/24"),
        (255, "10.0.255.0/24"),
    ],
)
def test_subnet_calculation(index, expected):
    network = IPv4Network("10.0.0.0/16")

    result = subnet_at_index(network, 24, index)

    assert result == IPv4Network(expected)


@pytest.mark.parametrize("index", [-1, 256, True])
def test_invalid_subnet_index(index):
    network = IPv4Network("10.0.0.0/16")

    with pytest.raises(ValueError):
        subnet_at_index(network, 24, index)


@pytest.mark.parametrize("prefix", [8, 33, True])
def test_invalid_subnet_prefix(prefix):
    network = IPv4Network("10.0.0.0/16")

    with pytest.raises(ValueError):
        subnet_at_index(network, prefix, 0)


def test_snapshot_type(config):
    result = generate_topology(config)

    assert isinstance(result, TopologySnapshot)


def test_allocation_count(config):
    result = generate_topology(config)

    assert len(result.allocations) == len(config.roles)


def test_role_order(config):
    result = generate_topology(config)

    roles = tuple(allocation.role for allocation in result.allocations)

    assert roles == config.roles


def test_reproducible_topology(config):
    assert generate_topology(config) == generate_topology(config)


def test_unique_allocations(config):
    result = generate_topology(config)

    networks = {allocation.cidr for allocation in result.allocations}

    assert len(networks) == len(config.roles)


def test_subnets_inside_parent(config):
    result = generate_topology(config)
    parent = IPv4Network(config.parent_cidr)

    for allocation in result.allocations:
        network = IPv4Network(allocation.cidr)

        assert network.subnet_of(parent)


def test_subnets_do_not_overlap(config):
    result = generate_topology(config)

    networks = [IPv4Network(allocation.cidr) for allocation in result.allocations]

    for first, second in combinations(networks, 2):
        assert not first.overlaps(second)


def test_subnet_prefix(config):
    result = generate_topology(config)

    for allocation in result.allocations:
        network = IPv4Network(allocation.cidr)

        assert network.prefixlen == config.subnet_prefix


def test_epoch_preserved(config):
    updated = replace(config, epoch=2)

    assert generate_topology(updated).epoch == 2


def test_exact_capacity(config):
    updated = replace(
        config,
        parent_cidr="10.0.0.0/30",
        subnet_prefix=31,
        roles=("web", "database"),
    )

    result = generate_topology(updated)

    networks = {allocation.cidr for allocation in result.allocations}

    assert networks == {
        "10.0.0.0/31",
        "10.0.0.2/31",
    }


def test_invalid_configuration(config):
    invalid = replace(config, epoch=-1)

    with pytest.raises(ConfigurationError):
        generate_topology(invalid)


def test_large_address_space(config):
    updated = replace(
        config,
        parent_cidr="0.0.0.0/0",
        subnet_prefix=32,
    )

    result = generate_topology(updated)

    assert len(result.allocations) == 3
