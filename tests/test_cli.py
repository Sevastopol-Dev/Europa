import json

import pytest

from europa.cli import main


def valid_arguments():
    return [
        "generate",
        "--parent-cidr",
        "10.0.0.0/16",
        "--subnet-prefix",
        "24",
        "--epoch",
        "1",
        "--roles",
        "web",
        "database",
    ]


def test_generate_stdout(capsys):
    result = main(valid_arguments())

    captured = capsys.readouterr()
    payload = json.loads(captured.out)

    assert result == 0
    assert payload["epoch"] == 1
    assert len(payload["allocations"]) == 2


def test_generate_file(tmp_path):
    destination = tmp_path / "topology.json"

    result = main(valid_arguments() + ["--output", str(destination)])

    assert result == 0
    assert destination.exists()

    payload = json.loads(destination.read_text())

    assert payload["schema_version"] == 1


def test_invalid_configuration(capsys):
    args = valid_arguments()
    args[args.index("--epoch") + 1] = "-1"

    result = main(args)

    captured = capsys.readouterr()

    assert result == 2
    assert "Configuration error" in captured.err


def test_missing_arguments():
    with pytest.raises(SystemExit) as exc:
        main(["generate"])

    assert exc.value.code == 2


def test_filesystem_failure(monkeypatch, capsys):
    def fail_write(*args, **kwargs):
        raise OSError("Simulated disk failure")

    monkeypatch.setattr(
        "europa.cli.write_snapshot",
        fail_write,
    )

    result = main(valid_arguments() + ["--output", "topology.json"])

    captured = capsys.readouterr()

    assert result == 1
    assert "Filesystem error" in captured.err


def test_invalid_configuration_no_output(tmp_path):
    destination = tmp_path / "invalid.json"

    args = valid_arguments()
    args[args.index("--epoch") + 1] = "-1"

    result = main(args + ["--output", str(destination)])

    assert result == 2
    assert not destination.exists()
