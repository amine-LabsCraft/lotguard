# Guide illustré de LotGuard

LotGuard décide si un lot de commandes CSV peut être chargé dans un entrepôt de données. Les règles métier sont écrites dans un contrat YAML. Python les applique et renvoie une décision : charger, bloquer ou corriger l'entrée.

**Objectif métier** : le chiffre d'affaires est calculé depuis un CSV quotidien. Un doublon le gonfle, un montant mal formé ou un client inconnu le fausse. Le responsable data doit pouvoir durcir une limite sans toucher au code.

Toutes les données sont fictives. Les commandes sont écrites pour PowerShell et se lancent depuis la racine du projet.

## Sommaire

- **Démarrer** : [Installation](#installation), [Carte des fichiers](#carte-des-fichiers), [Codes de sortie](#codes-de-sortie)
- **Comprendre** : [Architecture](#architecture), [Schéma](#schéma), [Montants](#montants), [Clients](#clients), [Contrat complet](#contrat-complet), [Rapport et diagnostic](#rapport-et-diagnostic)
- **Vérifier** : [Tests](#tests), [Intégration continue](#intégration-continue)
- **Consulter** : [Options YAML](#options-yaml), [Exemple commenté](#exemple-commenté), [Les trois lots](#les-trois-lots), [Dépannage](#dépannage), [Limites](#limites)
- **Pratiquer** : [Exercice corrigé](#exercice-corrigé), [Parcours de bout en bout](#parcours-de-bout-en-bout), [Démo](DEMO.md)

## Installation

Prérequis : [uv](https://docs.astral.sh/uv/) et un terminal ouvert à la racine du projet. Si Python 3.12 manque, uv peut l'installer. Internet n'est nécessaire que pour cette première étape.

```powershell
uv sync --locked
uv run --locked python tools/check.py base
```

La première commande installe exactement les versions inscrites dans `uv.lock`. La seconde doit finir par `LotGuard base OK`.

## Carte des fichiers

| Fichier | Rôle |
|---|---|
| `contracts/orders.yaml` | Contrat V1, quatre règles, conservé tel quel |
| `contracts/release.yaml` | Contrat V2, six règles |
| `contracts/schema.yaml` | Forme autorisée d'un contrat (JSON Schema écrit en YAML) |
| `lotguard/config.py` | Lecture sûre du YAML, validation, cohérence des bornes |
| `lotguard/engine.py` | Lecture des CSV, exécution des règles, statut du lot |
| `lotguard/__main__.py` | Commande, rapport JSON et code de sortie |
| `data/*.csv` | Trois lots fictifs et le référentiel `customers.csv` |
| `docs/index.html` | Simulateur pédagogique en HTML, CSS et JavaScript. Il recopie les règles, le contrôle réel reste en Python |
| `tests/` | Tests rapides |
| `mission/recette.py` | Recette figée de 26 cas |
| `tools/check.py` | Contrôles `base`, `docs` et `final` |
| `.github/workflows/ci.yml` | Contrôle automatique sur GitHub |

## Codes de sortie

| Code | Situation | stdout | stderr | Action |
|---|---|---|---|---|
| 0 | `pass` ou `warn` | rapport JSON | vide | Charger, et suivre les avertissements |
| 1 | `fail`, au moins une violation `error` | rapport JSON | vide | Bloquer et corriger les données |
| 2 | Contrat, lot ou référentiel inexploitable | vide | diagnostic | Corriger l'entrée et relancer |

Un orchestrateur ou une CI n'a besoin que du code. Un humain lit le rapport ou le diagnostic.

## Architecture

![Le contrat YAML est validé puis appliqué aux données CSV, et le rapport conduit au code 0, 1 ou 2](images/01-architecture.svg)

**Lecture de la figure** : suivre les numéros. Le contrat YAML (1) est relu et validé par `lotguard/config.py` (2). Les CSV (3) rejoignent `lotguard/engine.py` (4), qui applique chaque règle à tous les enregistrements. `lotguard/__main__.py` (5) imprime le rapport et choisit le code. Les traits pointillés mènent au code 2 : l'entrée est inexploitable, donc aucun rapport n'est produit.

Valeur suivie : `A01`, au deuxième enregistrement de `data/incident.csv`. Cet identifiant est déjà présent au premier enregistrement. La règle `order_once` signale donc `[2]`, le statut devient `fail` et le code vaut 1. Le lot est bloqué parce que cette règle porte `severity: error`.

```powershell
uv run --locked python -m lotguard contracts/orders.yaml data/incident.csv
$LASTEXITCODE
```

Résultat observé : `status` vaut `fail`, `order_once` contient `[2]` et le code est 1.

**Erreur fréquente** : prendre le code 1 pour une panne. C'est une décision métier, accompagnée d'un rapport complet. Correction : lire `failed_rows`, puis corriger les données. Seul le code 2 demande de réparer le contrat ou le fichier.

## Schéma

![Un contrat YAML annoté et quatre écritures de min, dont une seule est acceptée](images/02-schema.svg)

**Lecture de la figure** : en haut, lire de l'extérieur vers l'intérieur. Le document est un **mapping** (des paires `clé: valeur`). Sa clé `checks` contient une **séquence** (une liste). Chaque tiret y ouvre une règle, elle-même un mapping de **scalaires** (des valeurs simples). En bas, une seule écriture de `min` est acceptée.

Valeur suivie : le zéro de `min`. Écrit `0`, c'est un entier et la règle s'exécute. Écrit `"0"`, c'est du texte : `contracts/schema.yaml` le refuse et le code vaut 2. Le CSV n'est même pas ouvert, car un contrat ambigu ne doit prendre aucune décision.

Le schéma est lui aussi écrit en YAML. Trois idées à retenir dans [`contracts/schema.yaml`](../contracts/schema.yaml) :

```yaml
min:
  $ref: '#/$defs/bound'   # réutilise une définition ; sans guillemets, # ouvrirait un commentaire
# ...
- if:
    required: [kind]      # sans cette ligne, la condition réussirait si kind manquait
    properties:
      kind:
        const: range
  then:
    required: [min, max]  # obligatoires pour range
  else:
    propertyNames:        # interdits pour les autres règles
      not:
        enum: [min, max]
```

JSON Schema a deux limites ici. Il considère `1.0` comme un entier et ne sait pas comparer `min` à `max`. La fonction `_check_bounds` de `lotguard/config.py` ajoute ces deux contrôles.

```powershell
uv run --locked python -m pytest -q tests/test_v2_range.py -k "float or reversed or wrong"
```

Résultat observé : `8 passed`. Les bornes flottantes, les bornes inversées et les options placées sur la mauvaise règle sont refusées.

**Erreur fréquente** : citer un nombre « par sécurité ». Le diagnostic est `$.checks[4].min — '0' is not of type 'integer'` avec `contracts/release.yaml`. Correction : retirer les guillemets. L'indice `[4]` commence à 0 et désigne donc la cinquième règle.

## Montants

![Une cellule passe un contrôle de format puis un contrôle de bornes incluses entre 0 et 50000](images/03-montants.svg)

**Lecture de la figure** : suivre la cellule de gauche à droite. Elle doit d'abord contenir uniquement 1 à 18 chiffres. Elle est ensuite convertie en nombre et comparée aux bornes. Sur la droite, les deux points verts font partie de l'intervalle.

Trois valeurs suivies :

- `50000` passe, car la borne `max` est incluse.
- `50001` a un format correct, mais dépasse le plafond.
- `12.5` échoue dès le format. Le point n'est pas un chiffre, donc aucune comparaison n'a lieu. La colonne `amount_cents` attend des centimes entiers.

La règle `range` de `lotguard/engine.py` ne contient ni nom de colonne ni seuil. Elle lit `min`, `max` et `column` dans le contrat.

```powershell
uv run --locked python -m pytest -q tests/test_v2_range.py -k "cell or decision"
```

Résultat observé : `14 passed`. Le dernier test change seulement `max` de 20 à 15, et le même lot passe de `pass` à `fail`.

**Erreur fréquente** : écrire `max: 500` en pensant en euros. L'unité est le centime, donc 500 limite les commandes à 5 €. Correction : écrire `50000` pour 500 €.

## Clients

![Les clés client du lot sont rapprochées du référentiel et C99 ne trouve aucune correspondance](images/04-clients.svg)

**Lecture de la figure** : chaque flèche part d'une cellule `customer_id` du lot et rejoint la même clé dans `data/customers.csv`. `C01` sert deux fois, ce qui est permis. `C99` ne rejoint rien.

Valeur suivie : `C99`, au deuxième enregistrement. Le référentiel est sain et ne contient pas ce client, donc la commande est fausse : `customer_exists` signale `[2]` et le code vaut 1. Si le fichier `customers.csv` manquait, l'outil ne pourrait juger aucune commande. Le code serait 2, même pour une règle `warn`.

En YAML, `reference` est un **mapping imbriqué** : ses deux clés sont indentées d'un niveau de plus.

```yaml
- id: customer_exists
  kind: foreign_key
  column: customer_id
  reference:
    file: customers.csv    # nom simple, sans chemin
    column: customer_id
  severity: error
```

La fonction `reference_keys` de `lotguard/engine.py` cherche le fichier à côté du CSV contrôlé, jamais à côté du contrat. Elle refuse un lien qui sort de ce répertoire. Elle lit le référentiel une fois par règle et range les clés dans un `set`, dont la recherche ne ralentit pas avec le nombre de clients.

```powershell
uv run --locked python -m pytest -q tests/test_v2_foreign_key.py
```

Résultat observé sous Windows : `9 passed, 3 skipped`. Les trois tests ignorés créent des liens symboliques, ce que Windows interdit sans privilège. Un test de jonction Windows vérifie sur place le refus d'un lien sortant.

**Erreur fréquente** : retirer l'indentation de `file` et `column` sous `reference`. La clé `column` devient alors un doublon de celle de la règle et la lecture s'arrête avec le code 2. Correction : indenter les deux lignes de deux espaces de plus que `reference`.

## Contrat complet

![Tableau des six règles du contrat et des positions signalées pour les trois lots](images/05-contrat.svg)

**Lecture de la figure** : chaque ligne du tableau est une règle de `contracts/release.yaml`, dans l'ordre du fichier. Les trois dernières colonnes donnent les positions signalées pour chaque lot. Une liste vide `[]` veut dire « aucun écart ».

Valeur suivie : le canal `mobile` de `data/warning.csv`. La règle `channel_listed` le signale à la position 1. Avec `severity: warn`, le lot est chargé et signalé (code 0). Avec `severity: error`, la même position bloque le lot (code 1). La donnée n'a pas changé. Seule la politique écrite dans le YAML a changé.

L'expérience se fait dans une copie temporaire, pour garder le contrat intact :

```powershell
$essai = Join-Path $env:TEMP "lotguard-essai.yaml"
(Get-Content contracts/release.yaml -Raw -Encoding utf8) -replace 'severity: warn', 'severity: error' | Set-Content $essai -Encoding utf8
uv run --locked python -m lotguard $essai data/warning.csv
$LASTEXITCODE
Remove-Item $essai
```

Résultat observé : `status` passe de `warn` à `fail`, le code passe de 0 à 1, et `channel_listed` contient toujours `[1]`. Aucun fichier Python n'a été modifié.

**Erreur fréquente** : croire que `warn` arrête l'évaluation ou tolère un fichier cassé. Toutes les règles sont toujours évaluées, et un référentiel manquant donne 2 même pour une règle `warn`. Correction : réserver `warn` aux écarts que l'équipe accepte de charger.

## Rapport et diagnostic

![Matrice des cinq enregistrements et des six règles, avec trois écarts sur l'enregistrement 2](images/06-rapport.svg)

**Lecture de la figure** : une ligne par enregistrement du CSV, hors en-tête, et une colonne par règle. Le rapport JSON se lit en colonne : `failed_rows` rassemble les numéros signalés par une règle.

Enregistrement suivi : le numéro 2, `A01,C99,-5`. Il apparaît dans `order_once` (doublon), `amount_valid` (montant négatif) et `customer_exists` (client inconnu). Il compte pour trois violations, mais pour une seule commande. Le lot cumule donc huit violations sur quatre commandes.

```powershell
$rapport = uv run --locked python -m lotguard contracts/release.yaml data/incident.csv | ConvertFrom-Json
$rapport.checks | Where-Object { $_.failed_rows -contains 2 } | ForEach-Object { $_.id }
$positions = $rapport.checks | ForEach-Object { $_.failed_rows }
"$($positions.Count) violations, $(($positions | Sort-Object -Unique).Count) commandes"
```

Résultat observé : `order_once`, `amount_valid`, `customer_exists`, puis `8 violations, 4 commandes`. Ces règles sont exécutées par `lotguard/engine.py`.

**Erreur fréquente** : annoncer « huit commandes en erreur » en additionnant les listes. Correction : dédoublonner les positions avant de compter. Autre piège : l'enregistrement 2 est la ligne 3 du fichier, à cause de l'en-tête.

## Tests

![Une phrase du contrat devient un test rouge puis vert, et les deux familles de tests alimentent le contrôle final](images/07-tests.svg)

**Lecture de la figure** : en haut, suivre les cases 1 à 5. En bas, les deux familles de tests convergent vers un seul contrôle final.

Exemple suivi : la phrase « bornes incluses ». L'entrée est `max: 20` avec une cellule `20`, et le résultat attendu est une liste vide. Avant le développement, le test était rouge : le schéma refusait `min` et `max`. Après l'ajout de la règle, il est vert. Avoir vu l'échec prouve que le test détecte bien l'absence de la règle.

```powershell
uv run --locked python -m pytest -q
uv run --locked python -m pytest -q mission/recette.py
```

Résultat observé sous Windows : `63 passed, 3 skipped` pour les tests rapides, puis `26 passed` pour la recette. Les nouveaux tests sont dans `tests/test_v2_range.py` et `tests/test_v2_foreign_key.py`.

**Erreur fréquente** : s'arrêter au vert de la première commande. Elle n'exécute pas la recette. Correction : terminer par `tools/check.py final`. Second piège : un test qui attend le code 2 peut réussir parce que la règle est encore inconnue. Il faut aussi des cas qui attendent un résultat précis.

## Intégration continue

![Un push ou une pull request déclenche quatre étapes sur un runner Ubuntu, et tout échec arrête la suite](images/08-ci.svg)

**Lecture de la figure** : partir du déclencheur à gauche, puis suivre les quatre étapes. Un trait pointillé descend de chaque étape vers l'échec : les étapes suivantes ne s'exécutent pas et le job devient rouge.

Exemple suivi : une modification qui oublierait la borne `max`. La position 4 disparaîtrait de `amount_valid`, la recette échouerait à l'étape 4 et le job serait rouge. La proposition ne devrait alors pas être fusionnée.

Le fichier `.github/workflows/ci.yml` reprend les commandes locales. Trois choix à savoir expliquer :

- `permissions: contents: read` donne au job le droit de lire le dépôt, rien de plus.
- Les actions sont figées par empreinte, et uv par numéro de version. Deux exécutions utilisent donc les mêmes outils.
- `"3.12"` est entre guillemets. Sans eux, YAML lit un nombre, et `3.10` deviendrait `3.1`.

```powershell
uv sync --locked
uv run --locked python tools/check.py final
```

Résultat observé en local, sous Windows : la dernière ligne est `LotGuard final OK`. Résultat observé sur GitHub, sous Ubuntu, lors de la [première exécution](https://github.com/amine-LabsCraft/lotguard/actions/runs/51670621601) : `65 passed, 1 skipped`, puis `26 passed` et `LotGuard final OK`. Les tests de liens symboliques, ignorés sous Windows, passent sous Linux. Le test ignoré est celui de la jonction, propre à Windows.

**Erreur fréquente** : ajouter `continue-on-error: true` pour obtenir un job vert. L'échec serait masqué. Correction : lire la première étape rouge, reproduire la même commande en local, puis corriger la cause.

## Options YAML

Champs de la racine :

| Champ | Type | Règle |
|---|---|---|
| `version` | entier | Vaut 1. C'est la version du format, pas du logiciel |
| `dataset` | chaîne | Minuscules, chiffres et `_`, commence par une lettre |
| `checks` | séquence | Au moins une règle. L'ordre est repris dans le rapport |

Champs de chaque règle :

| Champ | Type | Règles concernées |
|---|---|---|
| `id` | chaîne, unique dans le contrat | toutes |
| `kind` | `required`, `unique`, `allowed`, `range` ou `foreign_key` | toutes |
| `column` | chaîne, nom d'une colonne du lot | toutes |
| `severity` | `warn` ou `error` | toutes |
| `values` | séquence de chaînes distinctes | `allowed` seulement |
| `min`, `max` | entiers positifs ou nuls, `min` ≤ `max` | `range` seulement |
| `reference` | mapping avec `file` et `column` | `foreign_key` seulement |

Une option est obligatoire pour sa règle et interdite pour les autres. Tout champ inconnu est refusé.

| `kind` | Signale | Cas particulier |
|---|---|---|
| `required` | Les cellules vides | Les espaces extérieurs sont retirés avant le contrôle |
| `unique` | Les répétitions après la première occurrence | Les cellules vides sont ignorées |
| `allowed` | Les valeurs hors liste | Majuscules et minuscules sont distinctes |
| `range` | Un format incorrect ou un nombre hors bornes | Bornes incluses, 1 à 18 chiffres |
| `foreign_key` | Une clé vide ou inconnue | Comparaison en texte, `007` diffère de `7` |

## Exemple commenté

```yaml
version: 1                    # entier : version du format
dataset: orders               # chaîne, guillemets facultatifs
checks:                       # séquence : un tiret par règle
  - id: known_status
    kind: allowed
    column: status
    values: [paid, pending, refunded]   # séquence en style compact
    severity: error

  - id: channel_listed
    kind: allowed
    column: channel
    values:                   # la même structure, en style bloc
      - web
      - store
    severity: warn            # signale sans bloquer

  - id: amount_valid
    kind: range
    column: amount_cents
    min: 0                    # entier, sans guillemets
    max: 50000                # 500 € en centimes, borne incluse
    severity: error

  - id: customer_exists
    kind: foreign_key
    column: customer_id       # colonne du lot
    reference:                # mapping imbriqué
      file: customers.csv     # à côté du CSV contrôlé
      column: customer_id     # colonne du référentiel
    severity: error
```

Le contrat réel, [`contracts/release.yaml`](../contracts/release.yaml), commence par deux règles supplémentaires sur `order_id`.

## Les trois lots

```powershell
uv run --locked python -m lotguard contracts/release.yaml data/clean.csv
uv run --locked python -m lotguard contracts/release.yaml data/warning.csv
uv run --locked python -m lotguard contracts/release.yaml data/incident.csv
```

| Lot | Enregistrements | Statut | Code | Positions signalées |
|---|---|---|---|---|
| `clean.csv` | 3 | `pass` | 0 | aucune, les montants 0 et 50000 sont acceptés |
| `warning.csv` | 1 | `warn` | 0 | `channel_listed: [1]` |
| `incident.csv` | 5 | `fail` | 1 | `order_present: [3]`, `order_once: [2]`, `known_status: [3]`, `channel_listed: [4]`, `amount_valid: [2, 4, 5]`, `customer_exists: [2]` |

## Dépannage

Chaque diagnostic ci-dessous a été reproduit avec `contracts/release.yaml` ou une copie modifiée. Tous donnent le code 2.

| Diagnostic | Cause | Correction |
|---|---|---|
| `YAML invalide (ScannerError)` | Tabulation dans l'indentation | Indenter avec des espaces |
| `YAML invalide (DuplicateKeyError)` | Même clé écrite deux fois dans un mapping | Supprimer le doublon ou corriger l'indentation |
| `$.checks[4] — Additional properties are not allowed ('maxi' was unexpected)` | Faute de frappe | Écrire `max` |
| `$.checks[4] — 'max' is a required property` | Option oubliée | Ajouter `max` |
| `$.checks[4].min — '0' is not of type 'integer'` | Nombre entre guillemets | Retirer les guillemets |
| `$.checks[4] — min et max doivent être des entiers YAML` | Flottant comme `1.0` | Écrire `1` |
| `$.checks[4] — min 60000 dépasse max 50000` | Bornes inversées | Vérifier l'ordre et l'unité |
| `$.checks[3] — 'min' should not be valid under {'enum': ['min', 'max']}` | `min` placé sur une règle `allowed` | Déplacer l'option ou corriger `kind` |
| `$.checks[3].values[2] — True is not of type 'string'` | `true` sans guillemets dans `values` | Écrire `"true"` si le texte est voulu |
| `$.checks[5].reference.file — '../customers.csv' does not match …` | Chemin au lieu d'un nom simple | Placer le référentiel à côté du lot |
| `clean.csv — colonnes absentes ['amount']` | Colonne du contrat absente du CSV | Aligner `column` et l'en-tête |
| `customers.csv — clé customer_id en double à l'enregistrement 2` | Référentiel ambigu | Dédoublonner le référentiel |

`$.checks[4]` se lit « cinquième règle » : ces indices commencent à 0. Les numéros de `failed_rows` et des enregistrements commencent à 1.

## Limites

- Le lot et le référentiel sont chargés entièrement en mémoire. C'est adapté à de petits lots, pas à des fichiers de plusieurs gigaoctets.
- Un lot et un contrat sont contrôlés à la fois. LotGuard ne charge rien dans un entrepôt.
- Les montants sont des centimes entiers. Les remboursements négatifs, les devises et les décimales ne sont pas gérés.
- Les messages de validation du schéma viennent de la bibliothèque `jsonschema` et restent en anglais.
- Sous Windows sans privilège, trois tests de liens symboliques sont ignorés. Le refus d'un lien sortant y est vérifié avec une jonction. La CI exécute ces trois tests sous Linux.

## Exercice corrigé

**Énoncé (cinq minutes)** : l'équipe commerciale veut être prévenue quand un client commande plusieurs fois dans le même lot, sans bloquer le chargement. Écrire la règle `customer_repeat`. Prédire ensuite son résultat sur `clean.csv` et sur `incident.csv`.

Indice : aucun nouveau `kind` n'est nécessaire.

<details>
<summary>Voir la correction</summary>

```powershell
$essai = Join-Path $env:TEMP "lotguard-exercice.yaml"
Copy-Item contracts/release.yaml $essai
Add-Content $essai -Encoding utf8 @'

  - id: customer_repeat
    kind: unique
    column: customer_id
    severity: warn
'@
uv run --locked python -m lotguard $essai data/clean.csv
uv run --locked python -m lotguard $essai data/incident.csv
Remove-Item $essai
```

Résultat observé : `customer_repeat` vaut `[]` sur `clean.csv`, qui reste `pass`. Il vaut `[5]` sur `incident.csv`, car `C01` est déjà présent à l'enregistrement 1. Le lot incident reste `fail` à cause des autres règles.

Pièges : `severity: error` bloquerait un comportement normal, et ajouter `values` donnerait le code 2.

</details>

## Parcours de bout en bout

Le matin, `incident.csv` est bloqué. Voici le trajet complet, depuis une installation neuve jusqu'au chargement.

**1. Installer et contrôler l'outil.** Si cette étape échoue, inutile d'accuser les données.

```powershell
uv sync --locked
uv run --locked python tools/check.py base
```

**2. Constater la décision.**

```powershell
uv run --locked python -m lotguard contracts/release.yaml data/incident.csv
$LASTEXITCODE
```

Le code est 1 : le contrat et les fichiers sont sains, mais les données ne le sont pas.

**3. Regrouper par commande.** Les listes `failed_rows` donnent quatre enregistrements à reprendre.

| Enregistrement | Règles | Donnée en cause |
|---|---|---|
| 2 | `order_once`, `amount_valid`, `customer_exists` | `A01` répété, `-5`, `C99` |
| 3 | `order_present`, `known_status` | identifiant vide, `unknown` |
| 4 | `channel_listed`, `amount_valid` | `mobile` (avertissement), `50001` |
| 5 | `amount_valid` | `12.5` |

**4. Corriger à la source.** Le responsable du système d'origine fournit les bonnes valeurs. Personne ne les invente et personne n'assouplit le contrat pour faire passer le lot. L'exemple simule un export corrigé dans un dossier temporaire, avec le référentiel à côté.

```powershell
$dossier = Join-Path $env:TEMP "lotguard-corrige"
New-Item -ItemType Directory -Force $dossier | Out-Null
Copy-Item data/customers.csv $dossier
Set-Content (Join-Path $dossier "orders.csv") -Encoding utf8 @'
order_id,customer_id,amount_cents,status,channel
A01,C01,1200,paid,web
A02,C02,500,paid,store
A03,C02,42,pending,web
A04,C03,50000,pending,mobile
A05,C01,1250,refunded,web
'@
uv run --locked python -m lotguard contracts/release.yaml (Join-Path $dossier "orders.csv")
$LASTEXITCODE
Remove-Item -Recurse $dossier
```

**5. Décider.** Résultat observé : `status` vaut `warn`, `channel_listed` contient `[4]` et le code est 0. Le lot peut être chargé. Le canal `mobile` reste à traiter avec le métier : soit il est ajouté à `values`, soit il est corrigé à la source.

Pour présenter ce parcours en 90 secondes, suivre la [Démo](DEMO.md).
