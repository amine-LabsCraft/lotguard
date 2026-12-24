# Démo de LotGuard en 90 secondes

Préparer le terminal à la racine du projet, après `uv sync --locked`. Pour comprendre chaque partie, voir le [guide illustré](GUIDE.md).

## Déroulé

**0 à 15 s, le problème.** « Une équipe e-commerce calcule son chiffre d'affaires depuis un CSV quotidien. Un doublon le gonfle, un client inconnu le fausse. LotGuard décide si le lot peut être chargé, d'après un contrat YAML. »

**15 à 30 s, un lot sain.**

```powershell
uv run --locked python -m lotguard contracts/release.yaml data/clean.csv
$LASTEXITCODE
```

« Statut `pass`, code 0. Les montants 0 et 50000 passent, car les bornes sont incluses. »

**30 à 55 s, un lot bloqué.**

```powershell
uv run --locked python -m lotguard contracts/release.yaml data/incident.csv
$LASTEXITCODE
```

« Statut `fail`, code 1. L'enregistrement 2 apparaît dans trois règles : doublon, montant négatif et client inconnu. Au total, huit violations, mais quatre commandes à corriger. »

**55 à 80 s, changer la règle sans changer le code.**

```powershell
$essai = Join-Path $env:TEMP "lotguard-demo.yaml"
(Get-Content contracts/release.yaml -Raw -Encoding utf8) -replace 'severity: warn', 'severity: error' | Set-Content $essai -Encoding utf8
uv run --locked python -m lotguard contracts/release.yaml data/warning.csv
$LASTEXITCODE
uv run --locked python -m lotguard $essai data/warning.csv
$LASTEXITCODE
Remove-Item $essai
```

« Même commande, même position signalée. Avec `warn`, le code est 0. Avec `error`, il devient 1. »

**80 à 90 s, la preuve.** « Une recette figée de 26 cas et des tests ciblés vérifient ces décisions. Le même contrôle tourne sur GitHub Actions. »

## Extrait du résultat observé

Fin du rapport de `incident.csv` :

```text
{
  "id": "amount_valid",
  "severity": "error",
  "failed_rows": [2, 4, 5]
},
{
  "id": "customer_exists",
  "severity": "error",
  "failed_rows": [2]
}
```

Les listes sont ici sur une seule ligne pour la lecture.

## Changement purement YAML

| `severity` de `channel_listed` | Statut de `warning.csv` | Code | `failed_rows` |
|---|---|---|---|
| `warn` | `warn` | 0 | `[1]` |
| `error` | `fail` | 1 | `[1]` |

## Limite à annoncer

Le lot et le référentiel sont chargés entièrement en mémoire. C'est un choix adapté à de petits fichiers. Pour de gros volumes, il faudrait traiter le lot en flux, sachant que `unique` devrait quand même retenir les identifiants déjà vus.

## Phrase CV

> Projet d'apprentissage LotGuard : contrôle qualité de lots CSV piloté par des contrats YAML 1.2 (Python 3.12, JSON Schema, pytest). Cinq types de règles, trois codes de sortie exploitables en CI, 92 cas de test dont une recette de 26 cas, contrôle automatique avec GitHub Actions.

Les 92 cas se décomposent en 66 tests rapides et 26 cas de recette. Sous Windows, 89 réussissent et 3 sont ignorés, faute de droit de créer des liens symboliques. Sur GitHub, sous Ubuntu, 91 réussissent et 1 est ignoré, car il est propre à Windows. Adapter la phrase à ce que l'on sait expliquer sans notes, et indiquer si on le demande que le projet a été réalisé avec un assistant.

## Trois questions d'entretien

**1. Pourquoi écrire les règles en YAML plutôt que dans le code Python ?**

Pour séparer la décision métier de son exécution. Un responsable data peut relire et modifier `max: 50000` sans connaître Python, et la différence est lisible dans une revue. La contrepartie est qu'un contrat peut être mal écrit. C'est pourquoi il est validé par un schéma avant toute lecture des données : champ inconnu, option oubliée ou mauvais type donnent le code 2.

**2. Le schéma valide déjà `type: integer`. Pourquoi ajouter un contrôle en Python ?**

Pour deux raisons. JSON Schema considère `1.0` comme un entier mathématique, alors que le contrat exige un entier YAML. Il ne sait pas non plus comparer deux champs, donc `min: 2` avec `max: 1` passerait. La fonction `_check_bounds` traite ces deux cas. Le booléen `true` est déjà refusé par le schéma, mais il faut rester vigilant : en Python, `isinstance(True, int)` est vrai. Le code compare donc `type(low) is not int`.

**3. Pourquoi un client inconnu donne-t-il 1 et un référentiel absent 2 ?**

Dans le premier cas, l'outil a pu juger et la commande est fausse : il faut corriger les données. Dans le second, il ne peut rien conclure. Répondre 1 accuserait des commandes peut-être correctes, et répondre 0 laisserait passer un lot non contrôlé. Le code 2 dit « réparer l'entrée et relancer ». Il s'applique même si la règle est en `warn`.
