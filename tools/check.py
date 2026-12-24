"""Contrôle local reproductible du kit ou de la livraison."""

import argparse
import hashlib
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from ruamel.yaml import YAML

ROOT = Path(__file__).resolve().parents[1]
TOPICS = ("architecture", "schema", "montants", "clients", "contrat", "rapport", "tests", "ci")


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def verify_materials():
    for line in Path("mission/base.sha256").read_text(encoding="utf-8").splitlines():
        expected, name = line.split("  ", 1)
        path = Path(name)
        require(path.is_file(), f"Support manquant — {name}")
        data = path.read_bytes().replace(b"\r\n", b"\n")
        require(hashlib.sha256(data).hexdigest() == expected, f"Support modifié — {name}")


def execute(*args):
    print("+", " ".join(args), flush=True)
    result = subprocess.run([sys.executable, "-m", *args], check=False)
    if result.returncode:
        raise SystemExit(result.returncode)


def verify_svg(path):
    require(path.is_file(), f"Figure manquante — {path}")
    raw = path.read_bytes()
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise SystemExit(f"SVG illisible — {path} — {exc}") from exc
    svg = "{http://www.w3.org/2000/svg}"
    require(root.tag == svg + "svg" and root.get("viewBox"), f"SVG ou viewBox absent — {path}")
    labels = ["".join(node.itertext()).strip() for node in root.iter(svg + "text")]
    require(any(labels), f"Libellés absents — {path}")
    shapes = ("rect", "circle", "ellipse", "line", "polyline", "polygon", "path")
    require(
        any(root.find(".//" + svg + tag) is not None for tag in shapes), f"Schéma vide — {path}"
    )
    require(not list(root.iter(svg + "script")), f"Script interdit — {path}")
    return hashlib.sha256(raw).digest()


def verify_docs():
    guide = Path("docs/GUIDE.md")
    require(guide.is_file(), "Guide global manquant — docs/GUIDE.md")
    body = guide.read_text(encoding="utf-8")
    readme = Path("README.md").read_text(encoding="utf-8")
    require("](docs/GUIDE.md)" in readme, "Lien vers le guide absent du README")
    require("](DEMO.md)" in body and Path("docs/DEMO.md").is_file(), "Démo ou lien manquant")
    expected = {f"{i:02}-{topic}.svg" for i, topic in enumerate(TOPICS, 1)}
    images = {p.name for p in Path("docs/images").glob("*.svg")}
    seen = set()
    for section in re.split(r"(?m)^## +", body)[1:]:
        figures = re.findall(r"!\[([^\]\n]*)\]\(images/([\w.-]+\.svg)\)", section)
        if not figures:
            continue
        require(len(figures) == 1, f"Prévoir un chapitre par figure — {section.splitlines()[0]}")
        alt, name = figures[0]
        require(alt.strip(), f"Texte alternatif absent — {name}")
        after = section.split(f"](images/{name})", 1)[1]
        caption = after.strip().removeprefix("**Lecture de la figure**")
        require(
            caption != after.strip() and caption.strip().split("```")[0].strip(),
            f"Explication attendue sous la figure — {name}",
        )
        require(
            re.search(r"(?ms)^```[^\n]*\n.+?^```", section), f"Bloc de commande absent — {name}"
        )
        digest = verify_svg(guide.parent / "images" / name)
        require(digest not in seen, f"Figure réutilisée — {name}")
        seen.add(digest)
        expected.discard(name)
        images.discard(name)
    require(not expected, f"Figures obligatoires à intégrer — {sorted(expected)}")
    require(not images, f"Figures à intégrer dans le guide — {sorted(images)}")
    print(f"Guide illustré — {len(seen)} figures vérifiées")


def verify_delivery():
    for name in ("contracts/release.yaml", "docs/DEMO.md", ".github/workflows/ci.yml"):
        path = Path(name)
        require(path.is_file() and path.stat().st_size, f"Livrable manquant — {name}")
    workflow = YAML(typ="safe", pure=True).load(Path(".github/workflows/ci.yml"))
    require(isinstance(workflow, dict), "Workflow YAML incorrect")
    events = workflow.get("on")
    require(
        isinstance(events, (dict, list)) and {"push", "pull_request"}.issubset(events),
        "Déclencheurs CI manquants",
    )
    require(workflow.get("permissions") == {"contents": "read"}, "Vérifier les permissions CI")
    require(workflow.get("jobs"), "Aucun job CI")
    require(any(Path("tests").glob("test_v2_*.py")), "Tests V2 manquants")


def main():
    os.chdir(ROOT)
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["base", "docs", "final"])
    args = parser.parse_args()
    verify_materials()
    if args.mode == "docs":
        verify_docs()
        return
    execute("ruff", "check", ".")
    execute("ruff", "format", "--check", ".")
    execute("pytest", "-q", "tests")
    if args.mode == "final":
        execute("pytest", "-q", "mission/recette.py")
        verify_delivery()
        verify_docs()
    print(f"LotGuard {args.mode} OK")


if __name__ == "__main__":
    main()
