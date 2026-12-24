import argparse
import csv
import json
import sys
from pathlib import Path

from .config import load_contract
from .engine import run


def main() -> int:
    parser = argparse.ArgumentParser(description="Vérifier un CSV selon un contrat YAML.")
    parser.add_argument("contract", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    try:
        report = run(load_contract(args.contract), args.csv)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"Entrée invalide — {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 1 if report["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
