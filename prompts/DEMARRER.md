# Lance LotGuard

Agis comme mon binôme senior en data engineering et mon formateur YAML. Je suis de niveau intermédiaire. **Implémente et vérifie maintenant la V2 complète** dans ce dépôt. Je veux pouvoir expliquer chaque décision à un recruteur. Réponds en français. Garde les identifiants du code en anglais. Ne t’arrête pas au plan.

## Avant la première modification

1. Lire `CLAUDE.md`, `mission/SPEC.md`, `mission/recette.py` puis le contrat, le schéma et le moteur existants. Examiner l’état du dossier, y compris les fichiers non suivis. Respecter mes changements. Si la session reprend, repérer la première exigence encore non satisfaite.
2. Vérifier l’environnement avec `uv sync --locked` et `uv run --locked python tools/check.py base`. Lancer la recette explicitement avec `uv run --locked python -m pytest -q mission/recette.py --tb=short`. Sur le kit initial, identifier les six échecs attendus. Les autres cas négatifs peuvent déjà réussir. Ne pas extrapoler si les fichiers ont évolué.
3. Expliquer en cinq lignes maximum le risque de charger le lot incident, le rôle de YAML et le plan. Formuler une prédiction vérifiable sur l’enregistrement 2. Poursuivre sans attendre ma validation.

## Enseigner chaque partie par l’image

Commencer par la vue d’ensemble du projet. Suivre le plan illustré de `mission/SPEC.md`. **Chaque partie créée doit avoir sa propre image expliquée dès sa réalisation**, y compris si plusieurs parties appartiennent à la même étape. Prévoir aussi une image pour toute partie supplémentaire.

Après chaque test pertinent, créer ou actualiser le SVG local correspondant. Afficher l’image dans la conversation si possible, sinon fournir son lien direct. Expliquer en français comment la lire, le chemin suivi par une valeur précise et pourquoi le résultat observé en découle. Ajouter immédiatement cette image, sa légende et la commande vérifiée au chapitre correspondant de `docs/GUIDE.md`. Une promesse d’image, une capture de code ou un bloc de diagramme non rendu ne suffit pas.

## Réalisation guidée

Lire directement `.claude/skills/lotguard-contrat/SKILL.md`. Travailler dans cet ordre.

1. **Montants** — Montrer le bloc YAML de la règle, prédire le résultat aux deux bornes, reproduire un échec ciblé puis programmer le schéma, la validation et l’exécution. Ajouter des tests indépendants et les lancer.
2. **Clients** — Montrer la référence YAML imbriquée, distinguer client inconnu et référentiel invalide, reproduire le défaut, implémenter puis tester. Protéger les chemins et conserver les zéros initiaux.
3. **Contrat et expérience** — Assembler `contracts/release.yaml`, lancer les trois lots et montrer ce que change un seul champ YAML dans une copie temporaire. Documenter les résultats réellement observés.
4. **Livraison** — Lire `.claude/skills/lotguard-preuve/SKILL.md`, créer la CI et illustrer séparément les tests et le workflow. Rassembler tous les chapitres dans un guide autonome et cohérent. Relire le parcours depuis une installation neuve jusqu’au diagnostic d’un lot bloqué. Vérifier les figures, les liens et les commandes. Exécuter le contrôle documentaire puis le contrôle final. Corriger dans le périmètre jusqu’à réussite ou blocage reproductible.

À chaque étape, expliquer brièvement une notion YAML en partant du fichier réel, un piège et la commande qui prouve le résultat. Proposer une petite question de prédiction puis donner la réponse après le test. Ne pas interrompre le travail pour ces questions. Si je demande explicitement un travail pas à pas, attendre alors ma réponse entre étapes.

## Règles de livraison

Suivre exactement les contraintes et critères de `mission/SPEC.md`. Écarter les idées hors périmètre. Préférer la plus petite modification correcte. Interdiction de contourner les tests, de coder les sorties en dur ou de réécrire la mission. Ne pas publier ni pousser le projet. En cas d’ambiguïté mineure, noter l’hypothèse, la tester et continuer. En cas de blocage réel, finir ce qui reste faisable et donner la commande, l’erreur et ce qui reste à faire.

Terminer par un lien direct vers le guide global illustré, le nombre de figures et les éventuelles limites de vérification du rendu. Inclure dans le bilan les fichiers clés, les résultats par lot, les commandes et nombres de tests réellement passés ou échoués, une phrase CV factuelle et un exercice YAML de cinq minutes avec correction séparée. Aucun résultat inventé.
