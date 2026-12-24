"""Règle foreign_key : client inconnu (code 1) ou référentiel inexploitable (code 2)."""

import json
import subprocess
import sys

import pytest

from lotguard import engine
from lotguard.config import load_contract

RULE = """version: 1
dataset: shipping
checks:
  - id: carrier_known
    kind: foreign_key
    column: carrier
    severity: {severity}
    reference:
      file: {file}
      column: code
"""


@pytest.fixture
def lot(tmp_path):
    """Contrat et données dans deux répertoires distincts."""
    (tmp_path / "rules").mkdir()
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "lot.csv").write_text("carrier\n007\n7\n007\n", encoding="utf-8")
    return tmp_path


def write_contract(lot, file="carriers.csv", severity="error"):
    path = lot / "rules" / "shipping.yaml"
    path.write_text(RULE.format(file=file, severity=severity), encoding="utf-8")
    return path


def write_reference(path, *codes):
    path.write_text("code,label\n" + "".join(f"{c},x\n" for c in codes), encoding="utf-8")
    return path


def cli(contract, source):
    return subprocess.run(
        [sys.executable, "-m", "lotguard", contract, source],
        capture_output=True,
        timeout=15,
        check=False,
    )


def assert_unusable(result, expected):
    assert result.returncode == 2 and not result.stdout
    assert expected in result.stderr and b"Traceback" not in result.stderr


def test_leading_zeros_are_significant(lot):
    write_reference(lot / "data" / "carriers.csv", "007", "8")
    report = engine.run(load_contract(write_contract(lot)), lot / "data" / "lot.csv")
    assert report["checks"][0]["failed_rows"] == [2]


def test_reference_is_beside_the_batch_not_the_contract(lot):
    write_reference(lot / "data" / "carriers.csv", "007")
    write_reference(lot / "rules" / "carriers.csv", "7")
    report = engine.run(load_contract(write_contract(lot)), lot / "data" / "lot.csv")
    assert report["checks"][0]["failed_rows"] == [2]


def test_unknown_key_and_missing_file_have_distinct_codes(lot):
    contract = write_contract(lot)
    assert_unusable(cli(contract, lot / "data" / "lot.csv"), b"carriers.csv")
    write_reference(lot / "data" / "carriers.csv", "8")
    result = cli(contract, lot / "data" / "lot.csv")
    assert result.returncode == 1 and not result.stderr
    assert json.loads(result.stdout)["checks"][0]["failed_rows"] == [1, 2, 3]


def test_missing_reference_is_code_2_even_for_a_warning(lot):
    assert_unusable(
        cli(write_contract(lot, severity="warn"), lot / "data" / "lot.csv"), b"carriers.csv"
    )


@pytest.mark.parametrize("codes", [("7", "7"), ("7", "")], ids=["doublon", "vide"])
def test_unusable_reference_names_the_record_without_its_value(lot, codes):
    write_reference(lot / "data" / "carriers.csv", *codes)
    contract = load_contract(write_contract(lot))
    with pytest.raises(ValueError, match="carriers.csv.*enregistrement 2$"):
        engine.run(contract, lot / "data" / "lot.csv")


def test_absolute_path_is_rejected_by_the_contract(lot):
    target = write_reference(lot / "carriers.csv", "007")
    contract = write_contract(lot, file=target.resolve().as_posix())
    with pytest.raises(ValueError, match=r"reference\.file"):
        load_contract(contract)
    assert_unusable(cli(contract, lot / "data" / "lot.csv"), b"reference.file")


def link(path, target):
    try:
        path.symlink_to(target)
    except OSError as exc:
        pytest.skip(f"liens symboliques indisponibles ici ({exc})")


def test_link_leaving_the_folder_is_rejected(lot):
    link(lot / "data" / "carriers.csv", write_reference(lot / "outside.csv", "007"))
    assert_unusable(cli(write_contract(lot), lot / "data" / "lot.csv"), b"le lien sort")


@pytest.mark.skipif(sys.platform != "win32", reason="jonctions propres à Windows")
def test_junction_leaving_the_folder_is_rejected(lot):
    """Même protection, sans le privilège exigé par les liens symboliques de Windows."""
    (lot / "outside").mkdir()
    subprocess.run(
        ["cmd", "/c", "mklink", "/J", lot / "data" / "carriers.csv", lot / "outside"],
        check=True,
        capture_output=True,
    )
    assert_unusable(cli(write_contract(lot), lot / "data" / "lot.csv"), b"le lien sort")


def test_link_inside_the_folder_is_accepted(lot):
    link(lot / "data" / "carriers.csv", write_reference(lot / "data" / "v1.csv", "007"))
    report = engine.run(load_contract(write_contract(lot)), lot / "data" / "lot.csv")
    assert report["checks"][0]["failed_rows"] == [2]


def test_link_loop_is_a_diagnostic_not_a_crash(lot):
    link(lot / "data" / "carriers.csv", lot / "data" / "carriers.csv")
    assert_unusable(cli(write_contract(lot), lot / "data" / "lot.csv"), b"carriers.csv")


def test_reference_is_read_once_per_rule(lot, monkeypatch):
    write_reference(lot / "data" / "carriers.csv", "007", "7")
    reads = []
    original = engine.read_rows

    def counting(path, columns):
        reads.append(path.name)
        return original(path, columns)

    monkeypatch.setattr(engine, "read_rows", counting)
    engine.run(load_contract(write_contract(lot)), lot / "data" / "lot.csv")
    assert reads == ["lot.csv", "carriers.csv"]
