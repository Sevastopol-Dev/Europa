import hashlib
import json

from europa.models import TopologyConfig
from europa.validation import validate_config

ALGORITHM_VERSION = "europa-seed-v1"


def canonical_payload(config: TopologyConfig) -> bytes:
    """Serialize a validated configuration consistently."""

    network = validate_config(config)

    payload = {
        "algorithm": ALGORITHM_VERSION,
        "parent_cidr": str(network),
        "subnet_prefix": config.subnet_prefix,
        "epoch": config.epoch,
        "roles": list(config.roles),
    }

    serialized = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )

    return serialized.encode("utf-8")


def derive_digest(config: TopologyConfig) -> bytes:
    """Generate a SHA-256 digest from the configuration."""

    payload = canonical_payload(config)

    return hashlib.sha256(payload).digest()


def derive_seed(config: TopologyConfig) -> int:
    """Convert the configuration digest into an integer seed."""

    digest = derive_digest(config)

    return int.from_bytes(digest, byteorder="big")
