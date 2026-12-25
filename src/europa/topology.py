from ipaddress import IPv4Network
from random import Random

from europa.determinism import derive_seed
from europa.models import (
    SubnetAllocation,
    TopologyConfig,
    TopologySnapshot,
)
from europa.validation import validate_config


def subnet_at_index(
    network: IPv4Network,
    prefix: int,
    index: int,
) -> IPv4Network:
    """Calculate a child subnet at a specific index."""

    if type(prefix) is not int:
        raise ValueError("Prefix must be an integer.")

    if not network.prefixlen <= prefix <= 32:
        raise ValueError("Invalid child subnet prefix.")

    capacity = 2 ** (prefix - network.prefixlen)

    if type(index) is not int or not 0 <= index < capacity:
        raise ValueError("Subnet index is outside valid bounds.")

    block_size = 2 ** (32 - prefix)
    base_address = int(network.network_address)

    address = base_address + (index * block_size)

    return IPv4Network((address, prefix))


def generate_topology(config: TopologyConfig) -> TopologySnapshot:
    """Generate a deterministic infrastructure topology."""

    network = validate_config(config)
    seed = derive_seed(config)

    capacity = 2 ** (config.subnet_prefix - network.prefixlen)

    generator = Random(seed)

    indices = generator.sample(
        range(capacity),
        k=len(config.roles),
    )

    allocations = tuple(
        SubnetAllocation(
            role=role,
            cidr=str(
                subnet_at_index(
                    network,
                    config.subnet_prefix,
                    index,
                )
            ),
        )
        for role, index in zip(
            config.roles,
            indices,
            strict=True,
        )
    )

    return TopologySnapshot(
        parent_cidr=str(network),
        epoch=config.epoch,
        allocations=allocations,
    )
