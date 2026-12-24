---
name: lotguard-contrat
description: Guide la conception du contrat YAML de LotGuard lors des demandes « ajoute range », « vérifie les références client » ou « explique le schéma YAML ».
---
# Concevoir une règle à partir des données

Lire `mission/SPEC.md`, `contracts/orders.yaml`, `contracts/schema.yaml` puis `lotguard/config.py`. Prendre un enregistrement précis, énoncer le résultat attendu et écrire d’abord un exemple YAML minimal.

1. Repérer le mapping racine, la séquence ordonnée des contrôles et les scalaires. Relier chaque champ nouveau à son type et à un contre-exemple. Montrer la différence entre `0`, `"0"` et `true`. Expliquer pourquoi la valeur de `$ref`, par exemple `'#/$defs/name'`, doit être citée pour que le dièse ne commence pas un commentaire.
2. Conserver le chargement sûr et le rejet des clés dupliquées. Utiliser `$defs` pour réutiliser la définition des noms. Fermer les objets avec `additionalProperties: false`. Déclarer les propriétés autorisées au bon niveau. Tester aussi les champs connus mais interdits pour la règle en cours. Une condition `if` peut réussir sur un champ absent, d’où la nécessité de `required`.
3. Séparer les contraintes structurelles, la relation entre deux bornes et les défauts d’une commande réelle. Examiner notamment `bool` en Python et la différence entre un entier YAML et le type mathématique integer de JSON Schema. Vérifier le schéma avec `Draft202012Validator.check_schema`.
4. Faire varier une limite ou une clé étrangère sans modifier le moteur. Vérifier la décision et le numéro exact d’enregistrement. Charger une référence une seule fois par règle et utiliser un ensemble pour les recherches. Conserver les clés textuelles.
5. Expliquer le coût en mémoire d’un lot chargé en entier. Garder ce compromis pour le volume pédagogique. Revenir à la feuille de route du prompt.

Pour chaque partie, dessiner le chemin d’une valeur réelle depuis le YAML ou le CSV jusqu’à la décision. Illustrer séparément le schéma, les bornes et la correspondance entre fichiers. Montrer la figure à Amine, en commenter un cas limite et relier sa légende au test exécuté dans `docs/GUIDE.md`. Suivre les noms et le format de `mission/SPEC.md`.

Vérification ciblée à choisir selon l’étape

```sh
uv run --locked python -m pytest -q mission/recette.py -k range
uv run --locked python -m pytest -q mission/recette.py -k foreign
```
