# ETAT BACKUP ZETA — 2026-12-06

## État en bref
- **Dernière action :** 06/12/2026 : jeu 6 de `zeta-backup-horsgit` réparé (commit `13a352a` poussé), archive chiffrée envoyée sur Proton, restauration testée ; passation `HANDOFF_BACKUP_20261206.md` rangée ici.
- **Chiffres clés :** archive Proton 193 385 151 octets (1 seule) ; restauration : 63 fichiers restaurés, 63 identiques (`sha256`), 0 différent.
- **Point bloquant :** aucun sur le jeu 6. Le point sensible n°9 du document privé du cluster dit encore « SECRET_LOCAL non sauvegardé ».
- **Prochaine action :** corriger le n°9 ; tester la rotation avec une 2e archive.

## Fait
| # | Action | Résultat |
|---|---|---|
| 1 | Cause trouvée : `git ls-files` sans `-z` écrit l'accent en octal, `tar` ne trouve pas le fichier | 🟢 prouvée (`od -c`, test `git ls-files`) |
| 2 | Correctifs C1 (`-z`), C2 (pré-contrôle), C3 (bilan honnête) ; revue de sécurité | 🟢 commit `13a352a` poussé, sans `--force` |
| 3 | Archive `secrets_20261206.tar.gz.gpg` sur Proton | 🟢 vue par `rclone lsl` : 193 385 151 octets, 19:31 |
| 4 | Test de restauration (dossier temporaire supprimé ensuite) | 🟢 d'après le handoff : 63/63 identiques ; sortie brute non vue par moi |
| 5 | Passation rangée dans le projet | 🟢 `claude/HANDOFF_BACKUP_20261206.md` |

## 3-2-1 pour les secrets
| Copie | Support | Statut |
|---|---|---|
| 1 | PC1 local | 🟢 |
| 2 | Hors site (Proton Drive, chiffré) | 🟢 restauration testée |
| 3 | Deuxième support local | 🟡 non établi (le rsync PC1→PC3 couvre logs, wiki, pdf, calculs : secrets non confirmés) |

## Décisions
| # | Décision | Statut |
|---|---|---|
| D10 | Jamais `--ignore-failed-read` pour l'archive des secrets | 🟢 respectée |
| D11 | Correctifs C1, C2, C3 | 🟢 appliqués (`13a352a`) |
| D12 | Rapports dans `pdf/backup/backup_<date>/` depuis le 12/12 (réorganisation, commit 477ef2b) ; auparavant `pdf/archive/backup_<date>/`, sans dossier `pdf/backup/` | 🟢 décidé par hprzeta |
| D13 | `pdf/backup/backup_20261206/` : commit ou non ? Le handoff attend un « go commit », mais la règle dit que `pdf/archive/` n'est pas commité | 🟢 clos le 12/12 par hprzeta : les 5 captures restent suivies sur Riemann_Lab_IA (commit 477ef2b) |

## Reste ouvert
- Corriger le point n°9 du document privé du cluster (PDF et animation).
- Passphrase gardée hors PC1 (jamais stockée) : à confirmer par hprzeta.
- Rotation (garder les 2 plus récentes) jamais exercée : une seule archive.
- Refaire le jeu 6 après tout changement important de `secrets_local` ou du dossier d'inventaire privé.
- Cron 02:30 `--auto` : n'inclut pas le jeu 6 (voulu, phrase de passe manuelle).
- Sync 2 PC3 → Proton (cron 02:00) : état à vérifier depuis septembre.
- Ancien état `claude/ETAT_BACKUP_ZETA_20261121.md` : à supprimer après accord de hprzeta.

<sub>Mis à jour le 2026-12-12 · 42 lignes</sub>
