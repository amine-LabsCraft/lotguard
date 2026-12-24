# LotGuard

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/lotguard-anime-nuit.svg">
  <img src="docs/assets/lotguard-anime.svg" alt="Animation : clean.csv et warning.csv franchissent la barrière avec le code 0, incident.csv est renvoyé avec le code 1">
</picture>

**Chaque nuit, un fichier de commandes demande à entrer dans l'entrepôt de données. LotGuard tient la barrière.** Les règles sont écrites dans un contrat YAML. Python les applique et rend une décision : charger, bloquer ou corriger l'entrée.

[![Guide illustré : comprendre, pas à pas](docs/assets/panneau-guide.svg)](docs/GUIDE.md) [![Démo : présenter en 90 secondes](docs/assets/panneau-demo.svg)](docs/DEMO.md) [![Simulateur : manipuler le contrat](docs/assets/panneau-simulateur.svg)](#passer-aux-commandes)

[![Contrôle LotGuard](https://github.com/amine-LabsCraft/lotguard/actions/workflows/ci.yml/badge.svg)](https://github.com/amine-LabsCraft/lotguard/actions/workflows/ci.yml)

## Un seul mot peut fermer la barrière

![Animation : avec severity warn, warning.csv entre avec le code 0. Avec severity error, le même lot est bloqué avec le code 1](docs/assets/un-mot.svg)

Un doublon, un montant mal formé ou un client inconnu fausse le chiffre d'affaires. Un responsable data peut durcir une règle dans [`contracts/release.yaml`](contracts/release.yaml) sans toucher au code.

## Prenez la garde

Il est 2 h du matin. Quatre lots attendent sur le quai et la barrière, cette nuit, c'est vous. Les montants vont de 0 à 50000 centimes, bornes incluses. Pour chaque lot, choisissez un geste, puis dépliez-le.

### 2 h 00, `clean.csv`

| Commande | Client | Montant | Statut | Canal |
|---|---|---|---|---|
| A01 | C01 | `0` | paid | web |
| A02 | C02 | `1299` | pending | store |
| A03 | C03 | `50000` | refunded | web |

<details>
<summary>J'ouvre la barrière</summary>

> **Bien vu.** `pass`, code 0. Les montants 0 et 50000 sont juste sur les bornes, et les bornes sont incluses.

</details>
<details>
<summary>Je bloque, ces montants sont suspects</summary>

> **Trop sévère.** Le lot était bon : `pass`, code 0. Pour refuser 50000, il faudrait écrire `max: 49999` dans le contrat. Le garde applique la règle, il ne l'invente pas.

</details>

### 2 h 10, `warning.csv`

| Commande | Client | Montant | Statut | Canal |
|---|---|---|---|---|
| A01 | C01 | `999` | paid | **mobile** |

Le contrat accepte les canaux `web` et `store`. Cette règle porte `severity: warn`.

<details>
<summary>Je bloque, ce canal n'est pas prévu</summary>

> **Pas cette nuit.** `warn`, code 0. L'écart est réel, mais le contrat demande de le signaler, pas d'arrêter le lot. Avec `severity: error`, vous auriez eu raison.

</details>
<details>
<summary>J'ouvre et je le note dans le registre</summary>

> **Exact.** `warn`, code 0. Le lot entre et le rapport garde la trace : `channel_listed`, position 1.

</details>

### 2 h 20, `incident.csv`

| Commande | Client | Montant | Statut | Canal |
|---|---|---|---|---|
| A01 | C01 | `1200` | paid | web |
| A01 | C99 | `-5` | paid | store |
| *(vide)* | C02 | `42` | unknown | web |
| A04 | C03 | `50001` | pending | mobile |
| A05 | C01 | `12.5` | refunded | web |

<details>
<summary>Je retire la commande la plus louche et j'ouvre</summary>

> **La barrière tombe.** Retirer la deuxième commande ne suffit pas : il reste un identifiant vide, un statut inconnu et deux montants refusés. Un garde ne trie pas les données, il les renvoie à la source.

</details>
<details>
<summary>Je bloque tout le lot</summary>

> **Bon réflexe.** `fail`, code 1. Le bon de contrôle ci-dessous détaille les écarts.

</details>

![Animation : le bon de contrôle de incident.csv s'imprime. Huit écarts sur quatre commandes, code 1, puis un tampon Bloqué](docs/assets/bon-de-controle.svg)

### 2 h 30, le contrat a changé

Le lot `clean.csv` se représente. Entre-temps, quelqu'un a modifié une ligne du contrat :

```yaml
min: "0"
```

<details>
<summary>J'ouvre, ce lot était bon tout à l'heure</summary>

> **Dangereux.** Entre guillemets, `"0"` est du texte, plus un nombre. La règle est illisible, donc personne ne sait si le lot est encore bon.

</details>
<details>
<summary>Je bloque, le lot est mauvais</summary>

> **Presque.** La barrière reste fermée, mais les commandes n'y sont pour rien. Répondre 1 accuserait des données peut-être correctes.

</details>
<details>
<summary>Je ne décide rien, je fais réparer le contrat</summary>

> **Vous avez l'œil.** Code 2. Aucun rapport, juste un diagnostic qui nomme le champ fautif :
>
> `$.checks[4].min — '0' is not of type 'integer'`

</details>

**Fin de la garde.** Vous connaissez maintenant les trois codes : 0 pour charger, 1 pour bloquer, 2 pour réparer l'entrée.

## Passer aux commandes

Le simulateur [`docs/index.html`](docs/index.html) reprend ce quai : on modifie le YAML ou les commandes et la barrière réagit. GitHub n'affiche que son code source. Il faut récupérer le dépôt, puis ouvrir la page dans un navigateur, sans installation ni connexion.

```powershell
Start-Process docs/index.html
```

## Installation

Prérequis : [uv](https://docs.astral.sh/uv/) et Python 3.12, qu'uv peut installer. Internet n'est nécessaire que la première fois. Lancer les commandes depuis la racine.

```powershell
uv sync --locked
uv run --locked python tools/check.py base
```

## Utilisation

![Animation : la même commande contrôle trois lots, avec les résultats pass code 0, warn code 0 et fail code 1](docs/assets/terminal.svg)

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

## 6 h 00, fin de garde

![Animation : le soleil se lève sur le quai, la barrière s'ouvre et un badge au nom d'Amine Ait Ali se balance](docs/assets/fin-de-garde.svg)

[![GitHub : voir mes dépôts](docs/assets/etiquette-github.svg)](https://github.com/amine-LabsCraft) [![Portfolio : visiter mon site](docs/assets/etiquette-portfolio.svg)](https://amine-aitali-5752.netlify.app/) [![Licence MIT : réutiliser ce projet](docs/assets/etiquette-licence.svg)](LICENSE)

**Auteur**

Amine Ait Ali : [GitHub](https://github.com/amine-LabsCraft), [portfolio](https://amine-aitali-5752.netlify.app/)

Projet sous [licence MIT](LICENSE).
