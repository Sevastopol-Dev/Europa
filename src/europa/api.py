from importlib.metadata import version
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from europa.contracts import snapshot_to_dict
from europa.models import TopologyConfig
from europa.topology import generate_topology
from europa.validation import (
    ConfigurationError,
    validate_config,
)

APP_VERSION = version("europa")

app = FastAPI(
    title="Europa",
    description="Deterministic infrastructure engine",
    version=APP_VERSION,
)


class TopologyRequest(BaseModel):
    model_config = ConfigDict(
        strict=True,
        extra="forbid",
    )

    parent_cidr: str = Field(max_length=18)
    subnet_prefix: int = Field(ge=0, le=32)
    epoch: int = Field(ge=0, le=2**63 - 1)

    roles: list[str] = Field(
        min_length=1,
        max_length=256,
    )

    def to_config(self) -> TopologyConfig:
        return TopologyConfig(
            parent_cidr=self.parent_cidr,
            subnet_prefix=self.subnet_prefix,
            epoch=self.epoch,
            roles=tuple(self.roles),
        )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/version")
def get_version() -> dict[str, str]:
    return {"version": APP_VERSION}


@app.post("/api/v1/topology/validate")
def validate(
    request: TopologyRequest,
) -> dict[str, Any]:
    config = request.to_config()

    try:
        network = validate_config(config)

    except ConfigurationError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    capacity = 2 ** (config.subnet_prefix - network.prefixlen)

    return {
        "valid": True,
        "parent_cidr": str(network),
        "capacity": capacity,
        "requested_roles": len(config.roles),
    }


@app.post("/api/v1/topology/generate")
def generate(
    request: TopologyRequest,
) -> dict[str, Any]:
    config = request.to_config()

    try:
        snapshot = generate_topology(config)

    except ConfigurationError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    return snapshot_to_dict(snapshot)
