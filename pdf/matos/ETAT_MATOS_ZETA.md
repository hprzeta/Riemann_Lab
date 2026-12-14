# ETAT — projet MATOS ZETA

## État en bref
- **Dernière action :** 14/12/2026 : R2 clos (inventaire du wiki corrigé d’après relevé, commit wiki `82ce842`) ; R1 et R3 clos ; SSD externe 2 To, 4 mini-caméras extérieures et onduleur autonome « en attente ».
- **Chiffres clés :** SSD 3,8 To rejeté définitivement (f3probe : 0 octet utilisable, retourné au vendeur le 21/06/2026) ; Micron 256 Go en service pour le vault.
- **Point bloquant :** aucun. Achats SSD, caméras et onduleur « en attente » et R4 ouvert : MATOS reste jaune.
- **Prochaine action :** R4, lever les points non vérifiés du relevé ; aucun achat par Claude.

> Rangé sous `claude/ETAT_MATOS_ZETA_20261214.md`. Point de départ de toute session (instructions §3.1).

## Objet

Matériel du projet zêta : machines PC1 à PC5, stockage, alimentation et onduleur, réseau physique, domotique liée au projet (caméras de surveillance).

## Fait

| Date | Quoi |
|---|---|
| 21/06/2026 | Recommandations SSD externe pour le vault (Objectif 2), après le disque à fausse capacité : Samsung T7 Shield 2 To ou Crucial X9 Pro 2 To, achat en circuit fiable, test `f3probe` à réception (`Recommandations_SSD_externe_RiemannLab.md` ; PDF en local dans `pdf/matos/`) |
| 08/07/2026 | 3 conversations : caméras de surveillance extérieure avec contrôle à distance, onduleur autonome (résultats non repris ici) |
| 21/11/2026 | Instructions créées selon le modèle commun (le projet n'en avait pas) |
| 21/11/2026 | Inventaire : 0 document au départ ; recommandations SSD ajoutées depuis ZETA FORMATION |
| 14/12/2026 | R1 clos (réponse de hprzeta) : SSD externe 2 To (T7 Shield ou X9 Pro), 4 mini-caméras extérieures et onduleur autonome : pas encore achetés, **en attente**, à garder |
| 14/12/2026 | R3 clos : règle `.claude/rules/matos.md` en place depuis le 21/11 (commit `7c6bc09`) |
| 14/12/2026 | R2 clos : PC1 à PC5 relevés, wiki corrigé (commit wiki `82ce842`) ; points non vérifiés reportés en R4 |

## Reste ouvert

| N° | Point | Statut |
|---|---|---|
| R1 | Résumer ici les choix faits (SSD du 21/06, caméras et onduleur du 08/07) : achetés, installés, abandonnés ? | **clos 14/12** : SSD, caméras, onduleur = en attente (pas encore achetés) |
| R2 | Vérifier que l'inventaire matériel du wiki (STACK.md, Architecture-Cluster-Zeta) est à jour | **clos 14/12** : corrigé et publié (commit wiki `82ce842`) |
| R3 | Règle Claude Code `.claude/rules/matos.md` | **clos 14/12** : règle en place (commit `7c6bc09`) |
| R4 | Points non vérifiés du relevé : SSD vault, disque de clone, version CUDA, état SMART, rôles et débit réseau | à faire |

## Décisions

| N° | Décision | Statut |
|---|---|---|
| D1 | Instructions selon le modèle commun ; dossier `pdf/matos/audit_matos_<AAAAMMJJ>/` | adoptée 21/11 |
| D2 | Tout disque est vérifié (f3probe, smartctl) avant usage ; aucun achat par Claude | adoptée 21/11 |

---
<sub>Mis à jour le 2026-12-14 · 44 lignes</sub>
