# Vérification de la sauvegarde PC1 → PC3 (14/12/2026)

**Projet :** BACKUP ZETA. **Prérequis concerné :** S9 (O11, chiffrement LUKS), « sauvegarde sur PC3 vérifiée ».

**Conclusion :** les calculs n'étaient pas sauvegardés sur PC3 ; ils le sont depuis 19 h 17. Un test de restauration sur 10 fichiers donne 10 identiques sur 10. La vérification porte sur un échantillon, pas sur tout le contenu.

## 1. Tableau de validation

| Point | Résultat | Statut |
|---|---|---|
| `calculs` copiés sur PC3 | 2241 fichiers, 8,69 Go (dont 183 de `calculs/optimisation`), `rc=0` | 🟢 |
| `logs`, `wiki`, `pdf` | copie `rc=0`, simulation : 0 à envoyer | 🟢 |
| Simulation `rsync -n` finale (5 dossiers) | 0 fichier à envoyer | 🟢 |
| Restauration de 10 fichiers | taille, date et `sha256` identiques sur PC1, PC3 et copie restaurée | 🟢 |
| Comparaison complète du contenu PC1 ↔ PC3 | non faite | 🟡 |
| Exclusion de `calculs/` vers ProtonDrive | testée avec de faux fichiers | 🟢 |
| Secrets sur PC3 | aucun ; non testés | 🟡 |
| `~/.config/zeta-secrets`, `~/.ssh`, `/mnt/data` | non couverts par les scripts lus | 🔴 |
| VAULT | monté à nouveau ; aucune sauvegarde dans les scripts lus | 🔴 |
| Passage automatique de 01 h 50 avec le nouveau script | pas encore observé | 🟡 |

## 2. Couverture après correction

| Donnée (PC1) | Script | Destination |
|---|---|---|
| `logs`, `wiki`, `pdf` | 01 h 50 | PC3, puis ProtonDrive à 02 h 00 |
| `calculs/`, `src/calculs/optimisation/calculs/` | 01 h 50 (nouveau) | PC3 seulement |
| Calculs de moins de 200 Ko | 02 h 30 | ProtonDrive |
| `md/`, mémoire Claude, suivi, `~/.config/zeta`, fichiers non suivis ou ignorés | 02 h 30 | ProtonDrive |
| Secrets (`secrets_local`, `SECRET_LOCAL`) | manuel, chiffré gpg | ProtonDrive |
| Dépôt | aucun des deux | GitHub |

Aucun des deux scripts n'utilise `--delete` ni `rclone sync`.

## 3. Test de restauration

Tirage aléatoire, graine 1797272411, de 19 h 20 à 19 h 41. Sorties complètes : `captures/test_restauration_20261214.txt`.

| N° | Fichier | Taille (octets) | `sha256` (début) | Résultat |
|---|---|---|---|---|
| 1 | `calculs/complement_5M_20261103/zeros_v13_T5000000_complete_20261103.csv` (le plus gros) | 904312197 | b3a98a34 | 🟢 |
| 2 | `src/…/calculs/v13_T1000_20260617_011944/…png` | 144733 | 46e6e06a | 🟢 |
| 3 | `calculs/v17_T100000_20261105_213331/checkpoints/worker_006.csv` | 2593125 | 04543992 | 🟢 |
| 4 | `calculs/v17_T898_902_20261103_180221/…png` | 132557 | bf36ad42 | 🟢 |
| 5 | `logs/run_T100000_v8_20260612_091722.log` | 13651 | 74f6b743 | 🟢 |
| 6 | `logs/run_T10000_v2.pid` | 7 | 2712cfb1 | 🟢 |
| 7 | objet git du wiki (`0b/22b3…`) | 4816 | e2b2bf27 | 🟢 |
| 8 | objet git du wiki (`cc/3450…`) | 22747 | 42a98612 | 🟢 |
| 9 | `pdf/telandroid/…/R23_ligne2027_2.jpg` | 53190 | 89c61397 | 🟢 |
| 10 | `pdf/site/maj_site_20261112/PROMPT_WIKI_…md` | 3510 | 48616050 | 🟢 |

Le dossier temporaire créé pour le test a été supprimé, et lui seul. Les deux premiers fichiers ont été relus (en-tête CSV et signature PNG). Les deux fichiers tirés dans le wiki sont des objets git : aucune page `.md` du wiki n'a été testée.

## 4. Changements horodatés (14/12)

| Heure | Machine | Changement | Retour en arrière |
|---|---|---|---|
| 18 h 40 | PC1 | copie préparée `zeta_backup_now.sh.nouveau` | supprimer le fichier |
| après 18 h 40 | PC1 | `zeta_backup_now.sh` remplacé : deux dossiers de calculs, `--partial` | `scripts/zeta_backup_now.sh.bak-20261214` |
| 18 h 42 | PC3 | `~/bin/zeta_proton.sh` : ajout de `--exclude '/calculs/**'` | `~/bin/zeta_proton.sh.bak-20261214` |
| 19 h 01 à 19 h 17 | PC1 → PC3 | copie de 8,69 Go par le bastion (`nohup`, verrou) | les fichiers restent sur PC3 |
| 19 h 20 à 19 h 41 | PC1 | test de restauration | sans objet |

Aucune crontab n'a été modifiée. Aucun commit ni push.

## 5. Constats

- **Débit :** environ 8,8 Mo/s de PC1 vers PC3 ; la restauration est beaucoup plus lente (le fichier de 904 Mo a pris l'essentiel des 21 minutes).
- **`rclone` 32 bits :** un dry-run sur PC3 a encore planté (`rc=2`), le second essai a réussi.
- **RAM de PC3 :** `memtester` 2048 Mo, 2 boucles, sans erreur (rapporté par hprzeta).
- **Ancien journal de 01 h 50 :** sous `cron` (`/bin/sh`), il notait bien le code d'échec (`rc=255` le 08/11). Le `rc=0` trompeur décrit dans le diagnostic du jour ne se reproduit que sous `bash`.
- **VAULT :** non détecté entre 07 h 36 et la soirée ; cause non établie (journal système effacé).
- **Journaux :** aucun passage automatique enregistré entre le 29/11 et le 14/12.

## 6. Non vérifié

1. Contenu de tous les fichiers PC1 ↔ PC3 (seuls 10 sont comparés par `sha256`).
2. Passages automatiques de 01 h 50, 02 h 00 et 02 h 30 avec les scripts modifiés.
3. Restauration complète (durée de plusieurs heures à distance, *non vérifiée*).
4. Date du dernier envoi de l'archive de secrets chiffrée, et son déchiffrement.
5. Résultat de `zeta-backup-status` avec les deux nouvelles étapes du journal.
6. Contenu PC3 ↔ ProtonDrive au-delà des fichiers comparés par le diagnostic (873 annoncés pour environ 4340 fichiers).

## 7. Correctifs proposés (non appliqués)

1. Comparaison complète par contenu (`rsync -anc`), de préférence sur le réseau de la maison.
2. `~/check_proton.sh` sur PC3 : remplacer l'ancien `~/bin/rclone` et revoir la règle correspondante de `CLAUDE.md`.
3. `zeta_backup_horsgit.sh` : faire remonter les erreurs `rclone` (`Code=2500`) dans le code retour.
4. Décider d'une sauvegarde pour le VAULT, `/mnt/data` et les secrets non couverts.
5. Une copie vers PC3 sans `--delete` ne garde qu'une version par fichier : un fichier abîmé sur PC1 écrase la copie au passage suivant. Envisager des versions datées.
6. Cible 3-2-1 non atteinte pour les gros calculs : deux exemplaires (PC1 et PC3), aucun sur ProtonDrive. Prévoir une troisième copie (disque externe, par exemple).
7. La règle `.claude/rules/archive.md` impose `~/bin/rclone` sur PC3, alors que `zeta_proton.sh` utilise `/usr/bin/rclone` depuis aujourd’hui : règle à mettre à jour après validation.

*Mis à jour le 2026-12-14*
