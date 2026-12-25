import hashlib
import json
from dataclasses import replace

import pytest

from europa.determinism import (
    ALGORITHM_VERSION,
    canonical_payload,
    derive_digest,
    derive_seed,
)
from europa.models import TopologyConfig
from europa.validation import ConfigurationError


@pytest.fixture
def config():
    return TopologyConfig(
        parent_cidr="10.0.0.0/16",
        subnet_prefix=24,
        epoch=1,
        roles=("web", "application", "database"),
    )


def test_seed_reproducibility(config):
    assert derive_seed(config) == derive_seed(config)


def test_equivalent_objects(config):
    duplicate = replace(config)

    assert derive_seed(config) == derive_seed(duplicate)


def test_epoch_changes_seed(config):
    updated = replace(config, epoch=2)

    assert derive_seed(config) != derive_seed(updated)


def test_network_changes_seed(config):
    updated = replace(config, parent_cidr="172.16.0.0/16")

    assert derive_seed(config) != derive_seed(updated)


def test_role_order_changes_seed(config):
    updated = replace(config, roles=tuple(reversed(config.roles)))

    assert derive_seed(config) != derive_seed(updated)


def test_digest_length(config):
    assert len(derive_digest(config)) == 32


def test_seed_range(config):
    seed = derive_seed(config)

    assert 0 <= seed < 2**256


def test_algorithm_version(config):
    payload = json.loads(canonical_payload(config))

    assert payload["algorithm"] == ALGORITHM_VERSION


def test_canonical_payload(config):
    expected = (
        b'{"algorithm":"europa-seed-v1","epoch":1,'
        b'"parent_cidr":"10.0.0.0/16",'
        b'"roles":["web","application","database"],'
        b'"subnet_prefix":24}'
    )

    assert canonical_payload(config) == expected


def test_digest_matches_sha256(config):
    expected = hashlib.sha256(canonical_payload(config)).digest()

    assert derive_digest(config) == expected


def test_invalid_configuration(config):
    invalid = replace(config, epoch=-1)

    with pytest.raises(ConfigurationError):
        derive_seed(invalid)
