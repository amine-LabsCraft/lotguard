"""Recette V2 figée. Lancer explicitement avec pytest mission/recette.py."""

import json
import subprocess
import sys

import pytest


def invoke(contract, source, code):
    result = subprocess.run(
        [sys.executable, "-m", "lotguard", contract, source],
        check=False,
        capture_output=True,
        timeout=15,
    )
    assert result.returncode == code, (result.stdout, result.stderr)
    if code == 2:
        assert result.stderr and not result.stdout and b"Traceback" not in result.stderr
        return None
    assert not result.stderr
    return json.loads(result.stdout)


def custom(tmp_path, rule, code, *, ref=None):
    contract = tmp_path / "nouveau.yaml"
    contract.write_text(
        "version: 1\ndataset: warehouse\nchecks:\n  - id: probe\n"
        "    column: x\n    severity: warn\n    " + rule.replace("\n", "\n    ") + "\n",
        encoding="utf-8",
    )
    folder = tmp_path / "lot test"
    folder.mkdir()
    source = folder / "batch.csv"
    source.write_text('x\n0\n 1 \n2\n3\n01\n-1\n+1\n1.0\n""\n1e0\n', encoding="utf-8")
    if ref is not None:
        (folder / "keys.csv").write_text(ref, encoding="utf-8-sig")
    return invoke(contract, source, code)


@pytest.mark.parametrize(
    ("limits", "failed"),
    [("min: 1\nmax: 2", [1, 4, 6, 7, 8, 9, 10]), ("min: 0\nmax: 0", list(range(2, 11)))],
)
def test_range_bounds(tmp_path, limits, failed):
    report = custom(tmp_path, "kind: range\n" + limits, 0)
    assert report == {
        "dataset": "warehouse",
        "rows": 10,
        "status": "warn",
        "checks": [{"id": "probe", "severity": "warn", "failed_rows": failed}],
    }


@pytest.mark.parametrize(
    "limits",
    [
        "min: 2\nmax: 1",
        "min: 0",
        "max: 3",
        "min: true\nmax: 1",
        'min: "0"\nmax: 1',
        "min: -1\nmax: 1",
        "min: 0\nmax: 1.5",
        "min: 0\nmax: 1\nvalues: [x]",
    ],
)
def test_range_invalid(tmp_path, limits):
    custom(tmp_path, "kind: range\n" + limits, 2)


FOREIGN = "kind: foreign_key\nreference: {file: keys.csv, column: code}"


def test_foreign_text_keys(tmp_path):
    report = custom(tmp_path, FOREIGN, 0, ref="code\n0\n 1 \n3\n")
    assert report["status"] == "warn"
    assert report["checks"] == [
        {"id": "probe", "severity": "warn", "failed_rows": [3, 5, 6, 7, 8, 9, 10]}
    ]


@pytest.mark.parametrize("ref", [None, "other\n1", "code\n1\n 1 ", 'code\n""', "code\n"])
def test_foreign_invalid_source(tmp_path, ref):
    custom(tmp_path, FOREIGN, 2, ref=ref)


@pytest.mark.parametrize(
    "rule",
    [
        FOREIGN + "\nmin: 1",
        FOREIGN.replace("code}", "code, other: x}"),
        FOREIGN.replace("keys.csv", "../keys.csv"),
        FOREIGN.replace("keys.csv", "./keys.csv"),
        "kind: foreign_key",
        "kind: required\nmin: 1",
        "kind: unique\nreference: {file: keys.csv, column: code}",
    ],
)
def test_foreign_invalid_config(tmp_path, rule):
    (tmp_path / "keys.csv").write_text("code\n1\n", encoding="utf-8")
    custom(tmp_path, rule, 2, ref="code\n1\n")


@pytest.mark.parametrize(
    ("name", "code", "status", "failed"),
    [
        ("incident", 1, "fail", [[3], [2], [3], [4], [2, 4, 5], [2]]),
        ("clean", 0, "pass", [[] for _ in range(6)]),
        ("warning", 0, "warn", [[], [], [], [1], [], []]),
    ],
)
def test_release(name, code, status, failed):
    report = invoke("contracts/release.yaml", f"data/{name}.csv", code)
    assert report["dataset"] == "orders"
    assert report["status"] == status
    assert report["rows"] == {"incident": 5, "clean": 3, "warning": 1}[name]
    assert [c["id"] for c in report["checks"]] == [
        "order_present",
        "order_once",
        "known_status",
        "channel_listed",
        "amount_valid",
        "customer_exists",
    ]
    assert [c["severity"] for c in report["checks"]] == ["error"] * 3 + ["warn", "error", "error"]
    assert [c["failed_rows"] for c in report["checks"]] == failed
