# Contrôleur (lecture seule)

Lancer : `python3 run_controleur.py` → écrit un rapport par lancement `controleur/rapports/AAAA-MM-JJ_HHMMSS.md` (UTC, jamais écrasé) et ajoute une ligne par jour à `controleur/journal.csv`.

**Ce qu'il fait** : vérifie que les fichiers de règles n'ont pas changé (empreintes dans `baseline.json` + `signals/REGLE_DECISION.sha256`), cherche `STOP`/`erreur.txt`, compare les bots à leurs limites (−25 % brique, −15 % total, de `PORTEFEUILLE01_CONSIGNES.md`), contrôle la fraîcheur des suivis, lit le prix de BTC (un seul site public, nombres seulement).

**Ce qu'il ne fait pas** : aucun ordre, aucune modification de règle ou de position, aucun apprentissage qui change une stratégie, aucun accès à un compte. Le texte venant du web n'est jamais lu comme une consigne. Il peut seulement SIGNALER ou SUGGÉRER de réduire.

**Évolution prévue** : toute règle nouvelle (allocation, filtre de régime) passe par une fiche gelée et le test à deux étapes (conception puis examen final), comparée aux tiers égaux.

**Auditeur (backtest contre simulation)** : `tradinglab/auditeur.py`. La référence `controleur/backtest_ref.json` est figée (période 2023-05-14 → 2026-12-04, antérieure au suivi, construite une seule fois, protégée par empreinte). Pour chaque brique (TURTLE-02, BAB-01, portage) il compare le rendement du bot au rendement attendu par le backtest sur le même nombre de jours, avec l'incertitude (écart-type × √jours). Il n'a aucun pouvoir : il signale seulement un écart > 2σ. Sur peu de jours aucun écart n'est une preuve.
