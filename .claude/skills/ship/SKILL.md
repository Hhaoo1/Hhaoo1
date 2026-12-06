---
name: ship
description: Livre le travail en cours. Vérifie les changements, lance les tests s'il y en a, commite et pousse sur la branche de travail. Utiliser quand l'utilisateur tape /ship ou demande de "livrer", "shipper", "commit et push".
---

# /ship : livrer les changements

Suis ces étapes dans l'ordre. Arrête-toi et explique le problème si une étape échoue.

1. **État du dépôt**
   - Lance `git status` et `git diff --stat`.
   - S'il n'y a aucun changement et rien à pousser, dis-le et arrête-toi.
   - Résume en quelques lignes ce qui a changé.

2. **Vérifications**
   - Ne commite jamais de fichiers secrets (`.env`, clés, `credentials.json`, `settings.local.json`). Signale-les à l'utilisateur.
   - Si le projet a des tests ou un linter (`package.json`, `pytest`, `Makefile`, etc.), lance-les.
   - Si un test échoue, montre l'erreur et ne commite pas. Ne désactive jamais un test pour passer.

3. **Commit**
   - Ajoute les fichiers concernés (pas de `git add` aveugle sur des fichiers suspects).
   - Écris un message de commit court et clair qui dit *ce qui* change et *pourquoi*.

4. **Push**
   - Pousse avec `git push -u origin <branche-courante>`.
   - En cas d'erreur réseau, réessaie jusqu'à 4 fois.
   - Ne force jamais le push (`--force`) sans accord explicite.

5. **Pull request**
   - N'ouvre une pull request que si l'utilisateur la demande (par exemple `/ship pr`).

6. **Compte rendu**
   - Termine par : branche, hash du commit, fichiers livrés, résultat des tests.
