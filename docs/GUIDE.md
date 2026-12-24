# Guide illustré de LotGuard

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
    properties:
      min: false          # interdits pour les autres règles
      max: false
```

JSON Schema a deux limites ici. Il considère `1.0` comme un entier et ne sait pas comparer `min` à `max`. La fonction `_check_bounds` de `lotguard/config.py` ajoute ces deux contrôles.

```powershell
uv run --locked python -m pytest -q tests/test_v2_range.py -k "float or reversed or wrong"
```

Résultat observé : `7 passed`. Les bornes flottantes, les bornes inversées et les options placées sur la mauvaise règle sont refusées.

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
