from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TopologyConfig:
    parent_cidr: str
    subnet_prefix: int
    epoch: int
    roles: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SubnetAllocation:
    role: str
    cidr: str


@dataclass(frozen=True, slots=True)
class TopologySnapshot:
    parent_cidr: str
    epoch: int
    allocations: tuple[SubnetAllocation, ...]
