import json
import subprocess
import sys
from pathlib import Path

import pytest

from lotguard.config import load_contract
from lotguard.engine import read_rows, run

CONTRACT = Path("contracts/orders.yaml")


def cli(contract, csv):
    return subprocess.run(
        [sys.executable, "-m", "lotguard", contract, csv],
        capture_output=True,
        timeout=15,
        check=False,
    )


@pytest.mark.parametrize(
    ("name", "code", "status", "failed"),
    [
        ("clean", 0, "pass", [[], [], [], []]),
        ("warning", 0, "warn", [[], [], [], [1]]),
        ("incident", 1, "fail", [[3], [2], [3], [4]]),
    ],
)
def test_cli(name, code, status, failed):
    source = Path("data") / f"{name}.csv"
    result = cli(CONTRACT, source)
    assert result.returncode == code, result.stderr
    assert not result.stderr
    assert json.loads(result.stdout) == {
        "dataset": "orders",
        "rows": {"clean": 3, "warning": 1, "incident": 5}[name],
        "status": status,
        "checks": [
            {"id": key, "severity": level, "failed_rows": failures}
            for key, level, failures in zip(
                ["order_present", "order_once", "known_status", "channel_listed"],
                ["error", "error", "error", "warn"],
                failed,
                strict=True,
            )
        ],
    }


def test_change_only_yaml(tmp_path):
    path = tmp_path / "strict.yaml"
    path.write_text(
        CONTRACT.read_text(encoding="utf-8").replace("severity: warn", "severity: error"),
        encoding="utf-8",
    )
    report = run(load_contract(path), Path("data/warning.csv"))
    assert report["status"] == "fail"


@pytest.mark.parametrize("contract", [CONTRACT, Path("missing.yaml")])
def test_invalid_input(contract, tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("wrong\nx\n", encoding="utf-8")
    result = cli(contract, path)
    assert result.returncode == 2 and not result.stdout
    assert result.stderr and b"Traceback" not in result.stderr


@pytest.mark.parametrize(
    "csv", ["", "key\n", "key,key\na,b", "key\na,b", 'key\n"oops', "key,\na,b"]
)
def test_reject_csv(tmp_path, csv):
    import csv as csv_module

    path = tmp_path / "invalid.csv"
    path.write_text(csv, encoding="utf-8")
    with pytest.raises((ValueError, csv_module.Error)):
        read_rows(path, {"key"})


def test_unique_ignores_blanks_and_counts_records(tmp_path):
    path = tmp_path / "orders.csv"
    path.write_text(
        'order_id,status,channel,note\n A ,paid,web,"un\ndeux"\n'
        "A,paid,web,ok\n ,paid,store,ok\n,paid,web,ok\nA,paid,web,ok\n",
        encoding="utf-8-sig",
    )
    report = run(load_contract(CONTRACT), path)
    assert [c["failed_rows"] for c in report["checks"]] == [[3, 4], [2, 5], [], []]
