"""Les numéros du rapport désignent les enregistrements, hors en-tête."""

import csv
import os
import re
from pathlib import Path

# Chiffres ASCII seulement. int() accepterait aussi « 1_5 », « +1 » ou d'autres alphabets.
DIGITS = re.compile(r"[0-9]{1,18}")


def read_rows(path: Path, columns: set[str]) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, [])
        if not header or len(header) != len(set(header)) or any(not c.strip() for c in header):
            raise ValueError(f"{path.name} — en-tête absent, vide ou dupliqué")
        missing = columns.difference(header)
        if missing:
            raise ValueError(f"{path.name} — colonnes absentes {sorted(missing)}")
        rows = []
        for i, row in enumerate(reader, start=1):
            if len(row) != len(header):
                raise ValueError(f"{path.name} — largeur invalide à l'enregistrement {i}")
            rows.append(dict(zip(header, (v.strip() for v in row), strict=True)))
    if not rows:
        raise ValueError(f"{path.name} — lot vide")
    return rows


def reference_keys(reference: dict, folder: Path) -> set[str]:
    """Lire les clés du référentiel voisin du lot. Un référentiel douteux arrête le contrôle."""
    name, column = reference["file"], reference["column"]
    path = Path(os.path.realpath(folder / name, strict=True))
    if not path.is_relative_to(os.path.realpath(folder)):
        raise ValueError(f"{name} — le lien sort du répertoire du lot")
    keys = set()
    for i, row in enumerate(read_rows(path, {column}), start=1):
        key = row[column]
        if not key or key in keys:
            defect = "en double" if key else "vide"
            raise ValueError(f"{name} — clé {column} {defect} à l'enregistrement {i}")
        keys.add(key)
    return keys


def violations(rule: dict, rows: list[dict[str, str]], folder: Path) -> list[int]:
    known = reference_keys(rule["reference"], folder) if rule["kind"] == "foreign_key" else set()
    seen = set()
    failures = []
    for i, row in enumerate(rows, start=1):
        value = row[rule["column"]]
        match rule["kind"]:
            case "required":
                bad = not value
            case "unique":
                bad = bool(value) and value in seen
                seen.add(value)
            case "allowed":
                bad = value not in rule["values"]
            case "range":
                bad = not DIGITS.fullmatch(value) or not rule["min"] <= int(value) <= rule["max"]
            case "foreign_key":
                bad = value not in known
            case _:
                raise ValueError("règle inconnue")
        if bad:
            failures.append(i)
    return failures


def run(contract: dict, source: Path) -> dict:
    rules = contract["checks"]
    rows = read_rows(source, {rule["column"] for rule in rules})
    results = [
        {
            "id": r["id"],
            "severity": r["severity"],
            "failed_rows": violations(r, rows, source.parent),
        }
        for r in rules
    ]
    levels = {r["severity"] for r in results if r["failed_rows"]}
    status = "fail" if "error" in levels else "warn" if "warn" in levels else "pass"
    return {"dataset": contract["dataset"], "rows": len(rows), "status": status, "checks": results}
