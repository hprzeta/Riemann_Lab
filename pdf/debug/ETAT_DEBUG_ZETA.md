# ETAT — projet DEBUG ZETA

## État en bref
- **Dernière action :** 21/11/2026 : instructions créées au modèle commun (le projet n'en avait pas) ; méthode de débogage en 5 étapes.
- **Chiffres clés :** Journal des bogues vide ; production V17 : jamais modifiée sans validation de hprzeta.
- **Point bloquant :** Aucun point bloquant.
- **Prochaine action :** consigner le premier bogue reproduit au journal.

> Rangé sous `claude/ETAT_DEBUG_ZETA_20261121.md`. Point de départ de toute session (instructions §3.1).

## Objet

Débogage du code du projet zêta (Python, C, C++) : reproduire, comprendre, corriger au plus petit, tester, sans régression sur la production.

## Fait

| Date | Quoi |
|---|---|
| 18-19/04/2026 | Conversation « Débogage programme zéros fonction zêta Riemann » (résultat non repris ici) |
| 21/11/2026 | Instructions créées selon le modèle commun (le projet n'en avait pas) ; méthode de débogage en 5 étapes en §8 |
| 21/11/2026 | Inventaire : 0 document, 0 fichier ; rien à nettoyer |
| 21/11/2026 | R1 fait : règle Claude Code `.claude/rules/diagnostics.md` créée (commit 7c6bc09), sur la branche `Riemann_Lab_IA` seulement (absente de `main`, `Riemann_Lab_C` et `Riemann_Lab_Test`) ; vérifié sur GitHub le 12/12/2026 |

## Journal des bogues

| Date | Symptôme | Cause | Correctif | Test ajouté |
|---|---|---|---|---|

## Reste ouvert

| N° | Point | Statut |
|---|---|---|

## Décisions

| N° | Décision | Statut |
|---|---|---|
| D1 | Instructions selon le modèle commun ; dossier `pdf/debug/debug_<AAAAMMJJ>/` | adoptée 21/11 |
| D2 | Sans reproduction, pas de correctif ; jamais de modification de la production V17 sans validation | adoptée 21/11 |

---
<sub>Mis à jour le 2026-12-12 · 42 lignes</sub>
