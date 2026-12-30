import argparse
import sys
from pathlib import Path

from europa.contracts import (
    snapshot_to_json,
    write_snapshot,
)
from europa.models import TopologyConfig
from europa.topology import generate_topology
from europa.validation import ConfigurationError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="europa",
        description="Deterministic infrastructure engine",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    generate = subparsers.add_parser(
        "generate",
        help="Generate an infrastructure topology",
    )

    generate.add_argument(
        "--parent-cidr",
        required=True,
    )

    generate.add_argument(
        "--subnet-prefix",
        type=int,
        required=True,
    )

    generate.add_argument(
        "--epoch",
        type=int,
        required=True,
    )

    generate.add_argument(
        "--roles",
        nargs="+",
        required=True,
    )

    generate.add_argument(
        "--output",
        type=Path,
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        config = TopologyConfig(
            parent_cidr=args.parent_cidr,
            subnet_prefix=args.subnet_prefix,
            epoch=args.epoch,
            roles=tuple(args.roles),
        )

        snapshot = generate_topology(config)

        if args.output is not None:
            path = write_snapshot(
                snapshot,
                args.output,
            )

            print(f"Snapshot written to {path}")

        else:
            print(
                snapshot_to_json(snapshot),
                end="",
            )

        return 0

    except ConfigurationError as exc:
        print(
            f"Configuration error: {exc}",
            file=sys.stderr,
        )

        return 2

    except OSError as exc:
        print(
            f"Filesystem error: {exc}",
            file=sys.stderr,
        )

        return 1


if __name__ == "__main__":
    raise SystemExit(main())
