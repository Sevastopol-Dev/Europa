from dataclasses import FrozenInstanceError

import pytest

from europa.models import (
    SubnetAllocation,
    TopologyConfig,
    TopologySnapshot,
)


def test_config_creation():
    config = TopologyConfig(
        parent_cidr="10.0.0.0/16",
        subnet_prefix=24,
        epoch=1,
        roles=("web", "database"),
    )

    assert config.epoch == 1
    assert config.subnet_prefix == 24
    assert len(config.roles) == 2


def test_config_is_immutable():
    config = TopologyConfig(
        parent_cidr="10.0.0.0/16",
        subnet_prefix=24,
        epoch=1,
        roles=("web",),
    )

    with pytest.raises(FrozenInstanceError):
        config.epoch = 2


def test_allocation_equality():
    first = SubnetAllocation("web", "10.0.1.0/24")
    second = SubnetAllocation("web", "10.0.1.0/24")

    assert first == second


def test_snapshot_composition():
    allocation = SubnetAllocation(
        role="web",
        cidr="10.0.1.0/24",
    )

    snapshot = TopologySnapshot(
        parent_cidr="10.0.0.0/16",
        epoch=1,
        allocations=(allocation,),
    )

    assert len(snapshot.allocations) == 1
    assert snapshot.allocations[0].role == "web"
    assert snapshot.allocations[0].cidr == "10.0.1.0/24"
