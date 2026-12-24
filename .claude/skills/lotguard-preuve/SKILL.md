---
name: lotguard-preuve
description: Encadre les demandes « vérifie LotGuard », « lance la recette » ou « prépare la démo CV » avec des tests et une preuve reproductible.
---
# Vérifier une livraison

Lire `mission/SPEC.md`, `mission/recette.py` et `tools/check.py`. En revue seule, ne modifier aucun fichier source.

1. Vérifier les trois cas métier avec les deux contrats. Comparer stdout, stderr et le code du processus. Une anomalie métier attendue donne 1 et du JSON. Une entrée inexploitable donne 2 et un diagnostic. Conserver les deux distinctions dans les tests et la CI.
2. Construire un contre-exemple temporaire avec un identifiant et des colonnes différents. Changer uniquement un champ YAML et expliquer l’effet. Vérifier que chaque nouveau contrôle a effectivement été exécuté. Un test qui exige 2 peut réussir dès le départ parce que la règle est encore inconnue.
3. Examiner le diff et les fichiers non suivis. Chercher les chemins absolus, données réelles, exclusions pytest, constantes de démonstration dans le moteur ou erreurs ignorées. Une première exécution sans commit peut laisser tous les fichiers non suivis.
4. Lancer `uv run --locked python tools/check.py final` depuis la racine. En cas d’échec, isoler le premier écart, faire une correction ciblée si autorisée, puis rejouer le contrôle complet. Conserver le code de sortie. Ne jamais modifier la recette ou recalculer le manifeste.
5. Relire le workflow et confronter ses commandes au terminal local. Indiquer clairement si aucun runner distant n’a été utilisé. Comparer deux sorties JSON de la même commande. Ne pas annoncer de gains de performance sans mesure.
6. Inclure dans `docs/DEMO.md` une démo de 90 secondes reproductible, une limite et trois questions d’entretien avec réponses. Distinguer les lignes concernées des violations multiples. Employer le nombre exact de tests observé en fin de session.
7. Vérifier `docs/GUIDE.md` depuis le lien du README. Comparer chaque figure aux fichiers, commandes et sorties observées. Ouvrir les rendus si possible, contrôler les contrastes, le cadrage, les légendes et les liens locaux. En cas de rendu inaccessible, le signaler. Exécuter `uv run --locked python tools/check.py docs` puis refaire le contrôle final après toute correction.
