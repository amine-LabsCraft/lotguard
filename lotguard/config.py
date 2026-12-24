"""Chargement YAML 1.2 puis validation structurelle et métier."""

import math
from pathlib import Path

from jsonschema import Draft202012Validator
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

SCHEMA = Path(__file__).resolve().parents[1] / "contracts" / "schema.yaml"


def _check_tree(node: object, seen: set[int]) -> None:
    """Limiter les valeurs au modèle JSON et refuser les conteneurs partagés."""
    if type(node) in (list, dict):
        if id(node) in seen:
            raise ValueError("alias de collection interdit")
        seen.add(id(node))
        if isinstance(node, dict):
            if any(type(key) is not str for key in node):
                raise ValueError("clé YAML non textuelle")
            node = node.values()
        for child in node:
            _check_tree(child, seen)
    elif type(node) not in (str, int, bool, type(None)):
        if type(node) is not float or not math.isfinite(node):
            raise ValueError("scalaire YAML non pris en charge")


def read_yaml(path: Path):
    parser = YAML(typ="safe", pure=True)
    parser.allow_duplicate_keys = False
    try:
        doc = parser.load(path.read_text(encoding="utf-8-sig"))
        _check_tree(doc, set())
    except (YAMLError, RecursionError, OverflowError, ValueError) as exc:
        raise ValueError(f"{path.name} — YAML invalide ({type(exc).__name__})") from exc
    return doc


def _check_bounds(rules: list[dict]) -> None:
    """Compléter JSON Schema, qui accepte 1.0 comme entier et ne compare pas deux champs."""
    for i, rule in enumerate(rules):
        if rule["kind"] != "range":
            continue
        low, high = rule["min"], rule["max"]
        if type(low) is not int or type(high) is not int:
            raise ValueError(f"$.checks[{i}] — min et max doivent être des entiers YAML")
        if low > high:
            raise ValueError(f"$.checks[{i}] — min {low} dépasse max {high}")


def load_contract(path: Path) -> dict:
    contract = read_yaml(path)
    validator = Draft202012Validator(read_yaml(SCHEMA))
    error = next(validator.iter_errors(contract), None)
    if error:
        raise ValueError(f"{error.json_path} — {error.message}")
    ids = [rule["id"] for rule in contract["checks"]]
    if len(set(ids)) != len(ids):
        raise ValueError("checks — identifiant de règle en double")
    _check_bounds(contract["checks"])
    return contract
