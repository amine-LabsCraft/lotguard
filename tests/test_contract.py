from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from lotguard.config import SCHEMA, load_contract, read_yaml

BASE = Path("contracts/orders.yaml")
SOURCE = BASE.read_text(encoding="utf-8")


def test_schema_and_contract():
    Draft202012Validator.check_schema(read_yaml(SCHEMA))
    assert load_contract(BASE)["checks"][2]["values"] == ["paid", "pending", "refunded"]


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("version: 1", "version: 2"),
        ("version: 1", "version: true"),
        ("version: 1", "version: 1\nversion: 1"),
        ("dataset: orders", "dataset: orders\nextra: true"),
        ("order_once", "order_present"),
        ("kind: required", "kind: typo"),
        ("severity: warn", "severity: fatal"),
        ("kind: unique", "kind: unique\n    values: [ok]"),
        ("kind: allowed", "kind: allowed\n    typo: 2"),
        ("[paid, pending, refunded]", "[paid, paid]"),
        ("[paid, pending, refunded]", "[paid, true]"),
        ("[paid, pending, refunded]", "[paid, 2025-12-01]"),
        ("    values: [paid, pending, refunded]", ""),
        ("dataset: orders", "dataset: !inconnu orders"),
        ("checks:", "checks: ["),
        ("checks:", "checks: []\n---\nchecks:"),
        ("dataset: orders", "dataset: &recursive [*recursive]"),
    ],
)
def test_reject_invalid_contract(tmp_path, old, new):
    modified = SOURCE.replace(old, new, 1)
    assert modified != SOURCE
    path = tmp_path / "invalid.yaml"
    path.write_text(modified, encoding="utf-8")
    with pytest.raises(ValueError):
        load_contract(path)


def test_yaml12_and_quoted_scalars(tmp_path):
    path = tmp_path / "types.yaml"
    path.write_text('[on, off, "true", "001", true, 1]', encoding="utf-8")
    assert read_yaml(path) == ["on", "off", "true", "001", True, 1]
