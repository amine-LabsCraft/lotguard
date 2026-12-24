# LotGuard

**Un contrat YAML décide si un lot de commandes peut entrer dans l'entrepôt de données.** Python lit le contrat, vérifie le CSV et renvoie une décision exploitable en intégration continue. Toutes les données sont fictives.

- **Problème** : un doublon, un montant mal formé ou un client inconnu fausse le chiffre d'affaires.
- **Réponse** : les règles sont dans [`contracts/release.yaml`](contracts/release.yaml). Un responsable data peut durcir une limite sans toucher au code.
- **Résultat** : un rapport JSON et un code de sortie, 0, 1 ou 2.

Pour comprendre le projet pas à pas, lire le [Guide illustré](docs/GUIDE.md). Pour le présenter en 90 secondes, suivre la [démo](docs/DEMO.md).

![Le contrat YAML est validé puis appliqué aux données CSV, et le rapport conduit au code 0, 1 ou 2](docs/images/01-architecture.svg)

## Installation

Prérequis : [uv](https://docs.astral.sh/uv/) et Python 3.12, qu'uv peut installer. Internet n'est nécessaire que la première fois. Lancer les commandes depuis la racine.

```powershell
uv sync --locked
uv run --locked python tools/check.py base
```

## Utilisation

```powershell
uv run --locked python -m lotguard contracts/release.yaml data/clean.csv
uv run --locked python -m lotguard contracts/release.yaml data/warning.csv
uv run --locked python -m lotguard contracts/release.yaml data/incident.csv
$LASTEXITCODE
```

| Lot | Statut | Code | Décision |
|---|---|---|---|
| `clean.csv` | `pass` | 0 | Charger |
| `warning.csv` | `warn` | 0 | Charger et signaler le canal mobile |
| `incident.csv` | `fail` | 1 | Bloquer : huit violations sur quatre commandes |
| Contrat, lot ou référentiel invalide | aucun | 2 | Lire le diagnostic sur stderr, corriger l'entrée |

Le dernier code 1 est attendu : c'est une décision, pas une panne. Dans le rapport, `failed_rows: [2]` désigne le deuxième enregistrement de données, hors en-tête. Le rapport ne recopie jamais les commandes.

## Écrire une règle

```yaml
- id: amount_valid
  kind: range
  column: amount_cents
  min: 0
  max: 50000
  severity: error
```

| `kind` | Contrôle | Option obligatoire |
|---|---|---|
| `required` | Cellule non vide | aucune |
| `unique` | Pas de répétition | aucune |
| `allowed` | Valeur dans une liste | `values` |
| `range` | Entier entre deux bornes incluses | `min` et `max` |
| `foreign_key` | Clé présente dans un CSV voisin du lot | `reference` |

`severity: warn` signale, `severity: error` bloque. Le guide détaille les [options et leurs types](docs/GUIDE.md#options-yaml), le [dépannage](docs/GUIDE.md#dépannage) et un [exercice corrigé](docs/GUIDE.md#exercice-corrigé).

## Vérifier

| Commande | Contenu |
|---|---|
| `uv run --locked python -m pytest -q` | Tests rapides, 66 cas |
| `uv run --locked python -m pytest -q mission/recette.py` | Recette figée, 26 cas |
| `uv run --locked python tools/check.py docs` | Structure du guide et de ses figures |
| `uv run --locked python tools/check.py final` | Livraison complète : supports, Ruff, tests, recette, livrables et guide |

Sous Windows sans privilège, trois tests rapides sur les liens symboliques sont ignorés. Le [workflow](.github/workflows/ci.yml) reprend le contrôle `final` à chaque push et pull request. Sa première exécution sur GitHub, sous Ubuntu, a réussi : ces trois tests y passent.

## Limites

Le lot et le référentiel sont lus entièrement en mémoire, ce qui convient aux petits fichiers. LotGuard contrôle un lot à la fois et ne charge rien dans un entrepôt.

## Travailler avec un assistant

Le dépôt est aussi un atelier. Le [cahier des charges](mission/SPEC.md) fixe le périmètre et le [prompt principal](prompts/DEMARRER.md) décrit les étapes. La commande `/lotguard` dans Claude Code vérifie la livraison et l'explique. Pour un second avis, utiliser le [prompt de revue](prompts/REVOIR.md) dans une nouvelle conversation.

Le manifeste `mission/base.sha256` repère les changements accidentels des supports. S'il signale un fichier, le comparer à l'archive de départ avant toute correction.
