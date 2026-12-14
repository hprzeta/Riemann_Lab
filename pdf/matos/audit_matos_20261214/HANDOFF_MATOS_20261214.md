# HANDOFF MATOS — 14/12/2026

## État
- **Correctif 1 fait** : `pdf/matos/ETAT_MATOS_ZETA.md` mis à jour (42 lignes), R1 et R3 clos. Sauvegarde locale `.bak-20261214`.
- **R2 relevé, pas clos** : PC1 à PC5 comparés ; corrections du wiki proposées, non appliquées.
- **MATOS reste jaune** tant que R2 n'est pas clos.

## Résultat de R2 (détail et diff : `RAPPORT_R2_MATOS_20261214.md`)

| État | Constat principal |
|---|---|
| 🔴 | Architecture : PC1 annoncé à 8 Go de RAM (16 Go réels) |
| 🔴 | Architecture : PC2 annoncé avec un disque IDE (les deux sont SATA) |
| 🔴 | Architecture : PC3 annoncé en Ubuntu 14.04 à quatre endroits (16.04.7 réel) |
| 🟡 | Disques système de PC1 et PC5 non annoncés ; processeur de PC5 imprécis |
| 🟡 | SSD vault, disque de clone, CUDA, SMART, rôles, réseau : non vérifiés |

## Changements horodatés

| Heure (14/12) | Changement |
|---|---|
| vers 05h55 | Deux `.md` extraits dans `src/ia/prompts/` (local) |
| vers 05h56 | Dossier `pdf/matos/audit_matos_20261214/` créé |
| 06h05 | `ETAT_MATOS_ZETA.md` écrit après « go code » |
| après 06h05 | Relevé de PC1 à PC5, rapport et HANDOFF |

## À faire
1. Valider ou non le diff proposé pour le wiki (`STACK.md`, `Architecture-Cluster-Zeta.md`).
2. Si souhaité, brancher le SSD vault et le Toshiba pour lever les « non vérifié ».
3. « go push » : commit local de l'état et de ce HANDOFF fait, non poussé. Le rapport R2 reste en local.

---
<sub>Mis à jour le 2026-12-14 · 33 lignes</sub>
