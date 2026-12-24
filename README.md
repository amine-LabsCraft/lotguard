# LotGuard

**Un contrat YAML décide si un lot de commandes peut entrer dans l’entrepôt de données.** Python lit le contrat, vérifie le CSV et renvoie une décision exploitable en intégration continue. Toutes les données sont fictives.

Ce dépôt est un atelier intermédiaire. La V1 fonctionne déjà. La mission V2 consiste à contrôler les montants et les références client, puis à automatiser les tests. Le livrable final doit permettre de justifier chaque décision de chargement devant un recruteur.

## Démarrer avec un assistant

Ouvrir un terminal dans ce dossier. Choisir un seul assistant pour travailler sur la même copie.

**Claude Code** • Exécuter `claude`, puis saisir cette commande dans la conversation.

```text
/lotguard
```

**ChatGPT avec accès aux fichiers ou Codex** • Ouvrir le dossier ou joindre l’archive LotGuard-starter.zip à une session capable d’extraire des fichiers et d’exécuter du code. Coller ce déclencheur. Il fonctionne aussi dans Claude si la commande est indisponible.

```text
Lance LotGuard. Si je t’ai fourni une archive, extrais-la et travaille à sa racine.
Lis AGENTS.md, CLAUDE.md et prompts/DEMARRER.md, puis exécute ce dernier intégralement.
Implémente la V2 de mission/SPEC.md avec moi en français. Montre les changements YAML,
vérifie chaque étape et conserve les tests fournis. Va jusqu’au contrôle final.
Crée, montre et explique une image distincte pour chaque partie dès sa réalisation.
Livre ensuite docs/GUIDE.md avec toutes les images intégrées et les commandes vérifiées.
Si tu travailles sur une archive, rends-moi le projet modifié en ZIP, sans environnement ni caches.
Indique les commandes réellement exécutées et toute vérification impossible.
```

Le [prompt principal](prompts/DEMARRER.md) impose les étapes de travail. Le [cahier des charges](mission/SPEC.md) fixe le périmètre et les critères de fin. Pour un second avis après livraison, utiliser [le prompt de revue](prompts/REVOIR.md) dans une nouvelle conversation ayant accès au résultat.

## Essai local en deux minutes

Utiliser Python 3.12 et uv depuis la racine. La première installation peut nécessiter Internet. Les contrôles eux-mêmes fonctionnent localement.

```powershell
uv sync --locked
uv run --locked python tools/check.py base
uv run --locked python -m lotguard contracts/orders.yaml data/clean.csv
uv run --locked python -m lotguard contracts/orders.yaml data/warning.csv
uv run --locked python -m lotguard contracts/orders.yaml data/incident.csv
$LASTEXITCODE
```

| Lot V1 | Résultat | Code | Décision |
|---|---|---|---|
| clean.csv | pass | 0 | Accepter |
| warning.csv | warn | 0 | Accepter et signaler le canal mobile |
| incident.csv | fail | 1 | Bloquer pour doublon, identifiant vide et statut inconnu |
| Fichier absent ou contrat invalide | diagnostic stderr | 2 | Corriger l’entrée et relancer |

Le dernier code 1 est attendu. Dans le rapport, `failed_rows: [2]` désigne le deuxième enregistrement de données. Une commande peut enfreindre plusieurs règles. Le rapport évite de réimprimer les commandes.

## Exercice de cinq minutes • passer d’une alerte à un blocage

Ouvrir [le contrat](contracts/orders.yaml). Sous `checks`, chaque tiret commence une règle. Dans le dernier élément, `values` contient une seconde liste. Le champ `severity` est au même niveau que `values`.

```yaml
- id: channel_listed
  kind: allowed
  column: channel
  values:
    - web
    - store
  severity: warn
```

Prédire ce qui arrive à la commande du lot `warning.csv` si le canal devient bloquant. Tester dans une copie, en gardant le contrat d’origine intact.

```powershell
New-Item -ItemType Directory -Force reports | Out-Null
Copy-Item contracts/orders.yaml reports/strict.yaml
```

Dans `reports/strict.yaml`, remplacer uniquement `severity: warn` par `severity: error`, puis exécuter

```powershell
uv run --locked python -m lotguard reports/strict.yaml data/warning.csv
$LASTEXITCODE
```

<details>
<summary>Voir le corrigé et le défi suivant</summary>

Le même enregistrement 1 échoue au contrôle `channel_listed`. Le statut passe de `warn` à `fail` et le code de 0 à 1. La règle de décision a changé, la commande reste identique.

Ajouter maintenant `- mobile` sous `- store` à la même indentation. Le lot passe en `pass`, code 0. Essayer ensuite de remplacer `mobile` par `true` sans guillemets. Le schéma attend du texte. Un booléen produit une erreur de contrat, code 2. Les guillemets de `"true"` en font une chaîne valide, mais le canal mobile reste inconnu.

</details>

## Vérifier la mission

La V2 comprendra un guide global en français et au moins huit schémas SVG. Chaque partie sera illustrée au moment de sa réalisation. Le [plan illustré](mission/SPEC.md#guide-global-illustré) indique les exemples à suivre et les livrables attendus.

| Commande depuis la racine | Attendu |
|---|---|
| `uv run --locked python tools/check.py base` | Intégrité des supports, Ruff et tests courants. 32 tests au départ. |
| `uv run --locked python -m pytest -q mission/recette.py` | 26 cas de recette. Six échecs prévus avant la réalisation de la V2. |
| `uv run --locked python tools/check.py docs` | Contrôle du guide et de ses illustrations. À lancer après leur création en V2. |
| `uv run --locked python tools/check.py final` | À la livraison, tous les tests passent, avec au moins six nouveaux cas et les livrables demandés. |

La [recette](mission/recette.py) est séparée des tests rapides pour que la V1 reste vérifiable. Les cas négatifs peuvent déjà passer lorsque le moteur ne connaît pas encore une règle. Le manifeste `mission/base.sha256` permet de repérer les changements accidentels apportés aux supports. Si le contrôle mentionne un fichier modifié, comparer ce fichier avec l’archive de départ avant toute correction.

Le dépôt local ne publie rien. Il n’interagit avec aucun véritable entrepôt. Le chargement intégral des CSV en mémoire convient aux petits lots de cet atelier.
