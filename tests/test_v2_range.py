"""Règle range : bornes du contrat, puis cellules du lot."""

import subprocess
import sys

import pytest

from lotguard.config import load_contract
from lotguard.engine import run

RULE = """version: 1
dataset: stock
checks:
  - id: weight_ok
    kind: range
    column: grams
    severity: error
    min: {low}
    max: {high}
"""


def write_contract(folder, low, high):
    path = folder / "stock.yaml"
    path.write_text(RULE.format(low=low, high=high), encoding="utf-8")
    return path


def write_cells(folder, *cells):
    path = folder / "stock.csv"
    path.write_text("grams,note\n" + "".join(f"{c},x\n" for c in cells), encoding="utf-8")
    return path


@pytest.mark.parametrize(
    ("cell", "accepted"),
    [
        ("10", True),
        ("20", True),
        ("9", False),
        ("21", False),
        ("0" * 16 + "15", True),
        ("0" * 17 + "15", False),
        ("1" * 19, False),
        ("\u0661\u0665", False),
        ("1\u00b2", False),
        ("15.0", False),
        ("1_5", False),
        ("1 5", False),
        ("", False),
    ],
    ids=[
        "borne-min",
        "borne-max",
        "sous-min",
        "sur-max",
        "18-chiffres",
        "19-chiffres-avec-zeros",
        "19-chiffres",
        "chiffres-arabes",
        "exposant-unicode",
        "decimale",
        "separateur-python",
        "espace-interne",
        "vide",
    ],
)
def test_cell_format_and_bounds(tmp_path, cell, accepted):
    contract = load_contract(write_contract(tmp_path, 10, 20))
    report = run(contract, write_cells(tmp_path, cell))
    assert report["checks"][0]["failed_rows"] == ([] if accepted else [1])
    assert report["status"] == ("pass" if accepted else "fail")


@pytest.mark.parametrize(("low", "high"), [("1.0", "2"), ("0", "2.0"), ("0", "1e2")])
def test_float_bound_is_a_contract_error(tmp_path, low, high):
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "lotguard",
            write_contract(tmp_path, low, high),
            write_cells(tmp_path, 1),
        ],
        capture_output=True,
        timeout=15,
        check=False,
    )
    assert result.returncode == 2 and not result.stdout
    assert b"checks[0]" in result.stderr and b"entiers" in result.stderr
    assert b"Traceback" not in result.stderr


def test_reversed_bounds_are_explained(tmp_path):
    with pytest.raises(ValueError, match="min 2 dépasse max 1"):
        load_contract(write_contract(tmp_path, 2, 1))


def test_only_yaml_changes_the_decision(tmp_path):
    source = write_cells(tmp_path, 12, 18)
    decisions = []
    for high in (20, 15):
        report = run(load_contract(write_contract(tmp_path, 0, high)), source)
        decisions.append((report["status"], report["checks"][0]["failed_rows"]))
    assert decisions == [("pass", []), ("fail", [2])]


@pytest.mark.parametrize(
    "option", ["values: [x]", "min: 0", "max: 1", "reference: {file: a.csv, column: b}"]
)
def test_known_option_on_the_wrong_rule_is_named(tmp_path, option):
    path = tmp_path / "wrong.yaml"
    path.write_text(
        "version: 1\ndataset: stock\nchecks:\n"
        f"  - {{id: a, kind: required, column: b, severity: warn, {option}}}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match=rf"checks\[0\] — '{option.split(':')[0]}' "):
        load_contract(path)
