import json
import os
import tempfile
from pathlib import Path
from typing import Any

from europa.models import TopologySnapshot

SCHEMA_VERSION = 1


def snapshot_to_dict(
    snapshot: TopologySnapshot,
) -> dict[str, Any]:
    """Transform a snapshot into an external data contract."""

    return {
        "schema_version": SCHEMA_VERSION,
        "parent_cidr": snapshot.parent_cidr,
        "epoch": snapshot.epoch,
        "allocations": [
            {
                "role": allocation.role,
                "cidr": allocation.cidr,
            }
            for allocation in snapshot.allocations
        ],
    }


def snapshot_to_json(snapshot: TopologySnapshot) -> str:
    """Serialize a topology snapshot into readable JSON."""

    payload = snapshot_to_dict(snapshot)

    return (
        json.dumps(
            payload,
            indent=2,
            sort_keys=True,
            ensure_ascii=True,
        )
        + "\n"
    )


def write_snapshot(
    snapshot: TopologySnapshot,
    destination: str | Path,
) -> Path:
    """Persist a snapshot using atomic file replacement."""

    path = Path(destination)
    content = snapshot_to_json(snapshot)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary_path: Path | None = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)

            temporary.write(content)
            temporary.flush()

            os.fsync(temporary.fileno())

        os.replace(temporary_path, path)

    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    return path
