# Bon de livraison • LotGuard V2

## Contexte et périmètre

Une équipe e-commerce calcule son chiffre d’affaires depuis un CSV quotidien. Un doublon gonfle le résultat. Un montant mal formé ou un client inconnu fausse les agrégations. Le responsable data doit pouvoir durcir une limite dans un contrat YAML sans toucher au code.

Périmètre intermédiaire, un lot local en mémoire, un contrat à la fois, données synthétiques uniquement. Conserver Python 3.12, uv, ruamel.yaml, jsonschema, pytest et Ruff. Aucun ajout de dépendance. Exclure ingestion réelle, réseau applicatif, SQL, Docker, cloud, interface web, orchestration, LLM, plugins dynamiques et syntaxe de code dans le YAML. Seule la définition du workflow CI est demandée côté hébergement.

**Fichiers modifiables pour la mission** • `lotguard/*.py`, `contracts/schema.yaml`, `contracts/release.yaml`, nouveaux `tests/test_v2_*.py`, `.github/workflows/ci.yml`, `README.md`, `docs/DEMO.md`, `docs/GUIDE.md`, `docs/images/*.svg`. Utiliser les dossiers temporaires du système pour les essais. Préserver tout le reste, y compris la recette, le manifeste et les fichiers d’Amine.

## Interface stable

```sh
uv run --locked python -m lotguard contracts/orders.yaml data/incident.csv
```

Conserver cette interface positionnelle et le format JSON actuel. Un unique objet sur stdout avec `dataset`, `rows`, `status` et `checks` dans l’ordre du YAML. Chaque résultat expose `id`, `severity`, `failed_rows` sans données brutes. Indices à partir de 1, hors en-tête, par enregistrement CSV, dans l’ordre. Évaluer toutes les règles, même après une erreur métier. Résultat déterministe.

| Situation | status | Code | Flux |
|---|---|---|---|
| Aucun écart | pass | 0 | JSON seul |
| Avertissements seuls | warn | 0 | JSON seul |
| Au moins une violation error | fail | 1 | JSON seul |
| Entrée invalide, même pour une règle warn | aucun | 2 | stdout vide, diagnostic utile sur stderr, aucune trace Python |

Conserver les contrôles de départ. Les cellules sont des chaînes après suppression des espaces extérieurs. `required` refuse le vide. `unique` ignore les vides et signale les répétitions après la première occurrence. `allowed` compare à une liste textuelle sensible à la casse. Les fichiers CSV sont en UTF-8 avec BOM facultatif et séparateur virgule. Une colonne requise absente, un en-tête vide ou dupliqué, un fichier sans données ou une largeur incohérente donnent 2.

## Contrat à réaliser

Créer `contracts/release.yaml` en reprenant version 1, dataset et quatre règles de `contracts/orders.yaml` dans le même ordre. V2 désigne la livraison logicielle. La version de format reste 1. Ajouter à la fin de `checks` ces deux éléments dans cet ordre.

```yaml
- id: amount_valid
  kind: range
  column: amount_cents
  min: 0
  max: 50000
  severity: error

- id: customer_exists
  kind: foreign_key
  column: customer_id
  reference:
    file: customers.csv
    column: customer_id
  severity: error
```

- **Schéma** • Garder les quatre champs communs obligatoires et les identifiants uniques. N’autoriser `values` que pour `allowed`, `min` et `max` que pour `range`, `reference` que pour `foreign_key`. Chaque option propre à une règle est obligatoire pour elle. Fermer les propriétés inconnues à chaque niveau. Conserver les contrôles de type, les protections du lecteur YAML et les codes de sortie. Les noms de colonnes et les seuils de démonstration sont absents du moteur.
- **range** • Deux entiers YAML non négatifs, booléens, flottants même intégraux et chaînes interdits. Exiger min ≤ max. Pour la cellule CSV, accepter uniquement de 1 à 18 chiffres ASCII, zéros initiaux permis, puis comparer numériquement, bornes incluses. Tout autre contenu, y compris vide, signe, exposant ou décimale, est une violation métier.
- **foreign_key** • `reference` contient exactement `file` et `column`. Nom simple selon `^[a-z][a-z0-9_]*[.]csv$`, sans chemin. Résoudre à côté du CSV contrôlé, indépendamment du répertoire du contrat. Refuser les liens qui sortent du répertoire. Réutiliser la lecture CSV. Colonne de référence selon la définition de nom existante. Fichier absent, illisible, invalide, sans clé, clé vide ou dupliquée dans le référentiel donnent 2. Construire un ensemble une fois par règle. Comparer les clés en texte, sans conversion numérique. Dans le lot, une clé vide ou inconnue est une violation. Les clients répétés sont permis.

## Résultats vérifiables

| Lot | Décision avec release.yaml | Violations supplémentaires |
|---|---|---|
| clean.csv | pass, 0 | aucune, les deux bornes sont présentes |
| warning.csv | warn, 0 | aucune, le canal mobile reste un avertissement |
| incident.csv | fail, 1 | amount_valid aux positions 2, 4, 5 et customer_exists à la position 2 |

Le lot incident cumule huit violations sur quatre enregistrements distincts. L’enregistrement 2 cumule doublon, montant négatif et client inconnu. Ne jamais sommer les violations pour compter les commandes concernées.

## Guide global illustré

Construire `docs/GUIDE.md` au fil du développement, puis en faire une documentation autonome en français. Un lecteur doit pouvoir reproduire la mission sans consulter la conversation. Chaque partie créée a sa propre illustration expliquée. Ce tableau fixe le minimum à couvrir.

| Partie | Fichier dans `docs/images/` | Ce que le lecteur doit comprendre |
|---|---|---|
| Architecture | `01-architecture.svg` | Comment le YAML et le CSV rejoignent le moteur, puis comment le rapport pilote la décision de chargement. |
| Schéma | `02-schema.svg` | Comment lire une liste de règles imbriquées et pourquoi le nombre `0` et la chaîne `"0"` donnent des validations différentes pour `min`. |
| Montants | `03-montants.svg` | Où se situent les bornes incluses, pourquoi `50001` dépasse le plafond et pourquoi `12.5` échoue avant la comparaison. |
| Clients | `04-clients.svg` | Comment rapprocher deux colonnes textuelles et distinguer un client absent du référentiel d’un fichier de référence invalide. |
| Contrat complet | `05-contrat.svg` | Comment les six règles s’appliquent et pourquoi changer seulement `severity` sur le canal mobile peut bloquer le lot. |
| Rapport et diagnostic | `06-rapport.svg` | Comment lire `failed_rows`, retrouver les trois anomalies du deuxième enregistrement et distinguer huit violations de quatre commandes touchées. |
| Tests | `07-tests.svg` | Comment un exemple de contrat devient un test avec entrée, résultat attendu, observation et correction. Distinguer les tests rapides de la recette. |
| Intégration continue | `08-ci.svg` | Quel événement déclenche le workflow, quelles étapes il exécute et où un échec arrête la livraison. Distinguer l’exécution locale du fonctionnement prévu sur GitHub. |

Pour toute partie supplémentaire, ajouter un chapitre et une nouvelle figure numérotée. Créer des SVG autonomes avec `viewBox`, libellés français en éléments `text`, formes ou traits visibles et contrastés. Utiliser une typographie lisible, des flèches explicites et des mots en complément des couleurs. Éviter chevauchements et texte coupé. Aucun script, service distant ou nouvelle dépendance.

Chaque chapitre illustré commence par un titre Markdown de niveau 2 (`##`). Y intégrer une seule figure sous la forme `![Description précise de la figure](images/01-architecture.svg)` en adaptant le texte et le fichier. Juste sous l’image, écrire **Lecture de la figure** en gras puis expliquer en quelques phrases le sens de lecture, une donnée concrète, la décision et sa cause. Relier cette explication au fichier concerné et à une commande réellement exécutée dans un bloc de code. Donner le résultat observé et une erreur fréquente avec sa correction.

Ouvrir le guide par l’objectif métier, les prérequis, l’installation reproductible depuis la racine et un sommaire cliquable. Inclure une carte des fichiers, les options YAML et leurs types, un exemple complet commenté, les trois lots, un tableau des codes 0, 1 et 2, le dépannage, les limites et un exercice corrigé. Conclure par un parcours de bout en bout sur l’incident. Lier la démo avec `[Démo](DEMO.md)` et le guide depuis le README avec `[Guide illustré](docs/GUIDE.md)`. Utiliser des chemins relatifs pour que le guide reste lisible après extraction du ZIP.

## Critères de fin

- [ ] Conserver la V1 verte. Les 26 cas de `mission/recette.py` doivent passer, sans exclusion, modification ni xfail.
- [ ] Ajouter au moins six cas pytest indépendants dans `tests/test_v2_*.py`. Couvrir au minimum la borne flottante 1.0, un chiffre non ASCII, un montant sur 19 chiffres, un changement de décision en modifiant seulement le YAML, une clé avec zéro initial et une référence vers un chemin absolu. Exiger les codes ou résultats précis. Vérifier le rejet des liens sortants si la plateforme le permet.
- [ ] Créer `.github/workflows/ci.yml` en YAML avec push et pull_request, permissions contents en lecture seule, runner Ubuntu, Python 3.12, installation de uv à version fixe, `uv sync --locked`, puis `uv run --locked python tools/check.py final`. Ne pas autoriser les échecs ni ajouter de secrets. Vérifier localement la syntaxe et les commandes. Aucune publication.
- [ ] Mettre le README à jour avec installation, exemples et codes. Dans `docs/DEMO.md`, donner une démo reproductible de 90 secondes, un extrait de résultat observé, un changement purement YAML et son effet, une limite, une phrase CV sans bénéfice inventé et trois questions d’entretien avec réponses.
- [ ] Pour chaque partie, montrer sa figure à Amine et l’expliquer dès sa création. Finaliser le guide, puis lancer `uv run --locked python tools/check.py docs`. Relire chaque chapitre et comparer les figures aux sorties observées. Vérifier le rendu si possible et signaler toute limite.
- [ ] Lancer `uv run --locked python tools/check.py final`. Le script vérifie l’intégrité des supports, le formatage, le lint, les tests, les livrables et la structure du guide illustré. Relire manuellement le workflow et les documents. Le script ne juge ni la lisibilité ni la qualité des explications.
