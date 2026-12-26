import json
from pathlib import Path

import pytest

from europa.contracts import (
    SCHEMA_VERSION,
    snapshot_to_dict,
    snapshot_to_json,
    write_snapshot,
)
from europa.models import (
    SubnetAllocation,
    TopologySnapshot,
)


@pytest.fixture
def snapshot():
    return TopologySnapshot(
        parent_cidr="10.0.0.0/16",
        epoch=1,
        allocations=(
            SubnetAllocation(
                role="web",
                cidr="10.0.42.0/24",
            ),
            SubnetAllocation(
                role="database",
                cidr="10.0.91.0/24",
            ),
        ),
    )


def test_dictionary_contract(snapshot):
    result = snapshot_to_dict(snapshot)

    assert isinstance(result, dict)
    assert result["epoch"] == 1
    assert result["parent_cidr"] == "10.0.0.0/16"


def test_schema_version(snapshot):
    result = snapshot_to_dict(snapshot)

    assert result["schema_version"] == SCHEMA_VERSION


def test_allocation_order(snapshot):
    result = snapshot_to_dict(snapshot)

    roles = [allocation["role"] for allocation in result["allocations"]]

    assert roles == ["web", "database"]


def test_valid_json(snapshot):
    result = json.loads(snapshot_to_json(snapshot))

    assert result == snapshot_to_dict(snapshot)


def test_reproducible_serialization(snapshot):
    assert snapshot_to_json(snapshot) == snapshot_to_json(snapshot)


def test_write_snapshot(snapshot, tmp_path):
    destination = tmp_path / "topology.json"

    result = write_snapshot(snapshot, destination)

    assert isinstance(result, Path)
    assert result == destination
    assert destination.exists()

    payload = json.loads(destination.read_text(encoding="utf-8"))

    assert payload == snapshot_to_dict(snapshot)


def test_create_parent_directories(snapshot, tmp_path):
    destination = tmp_path / "output" / "epoch-001" / "topology.json"

    write_snapshot(snapshot, destination)

    assert destination.exists()


def test_replace_existing_file(snapshot, tmp_path):
    destination = tmp_path / "topology.json"

    destination.write_text(
        "previous content",
        encoding="utf-8",
    )

    write_snapshot(snapshot, destination)

    result = json.loads(destination.read_text(encoding="utf-8"))

    assert result == snapshot_to_dict(snapshot)


def test_temporary_file_cleanup(snapshot, tmp_path):
    destination = tmp_path / "topology.json"

    write_snapshot(snapshot, destination)

    assert list(tmp_path.iterdir()) == [destination]


def test_failed_replacement(
    snapshot,
    tmp_path,
    monkeypatch,
):
    destination = tmp_path / "topology.json"

    destination.write_text(
        "original content",
        encoding="utf-8",
    )

    def simulated_failure(*args, **kwargs):
        raise OSError("Simulated replacement failure.")

    monkeypatch.setattr(
        "europa.contracts.os.replace",
        simulated_failure,
    )

    with pytest.raises(OSError):
        write_snapshot(snapshot, destination)

    assert destination.read_text(encoding="utf-8") == "original content"

    assert list(tmp_path.iterdir()) == [destination]


def test_failed_sync(
    snapshot,
    tmp_path,
    monkeypatch,
):
    destination = tmp_path / "topology.json"

    destination.write_text(
        "original content",
        encoding="utf-8",
    )

    def simulated_failure(*args, **kwargs):
        raise OSError("Simulated synchronization failure.")

    monkeypatch.setattr(
        "europa.contracts.os.fsync",
        simulated_failure,
    )

    with pytest.raises(OSError):
        write_snapshot(snapshot, destination)

    assert destination.read_text(encoding="utf-8") == "original content"

    assert list(tmp_path.iterdir()) == [destination]
