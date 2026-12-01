---
title: "Archive de session — 1er décembre 2026 (guides de scripts, alias zeta-, skills)"
author: "hprzeta — Claude Code (PC1)"
---

> Archive de la session du 01/12/2026. Les consignes de hprzeta sont citées telles quelles en bloc de citation (fautes de frappe comprises) ; aucun extrait de code ni de diff n'est reproduit, aucune adresse réseau. Les « go » qui ne font que valider l'étape précédente sont regroupés.

## 1. Bilan initial des scripts et des guides (lecture seule)

> point sur les script depuis les dernier mise a jour de zeta-script et des guide sripts . Lit ces fifferent dossier afin de metre a jour les doc script depui le 1 nov semble dater le dernir md et pdf : /home/riemann/projet_zeta/scripts /home/riemann/projet_zeta/md/script /home/riemann/projet_zeta/pdf/script /home/riemann/projet_zeta/pdf/script_public . prcour wiki handof et dresse moi ton bilan

**Réponse directe.** Le guide des scripts datait du 01/11 ; depuis, 36 fichiers de scripts avaient changé, 12 scripts et un dossier `tools/` étaient absents du guide, et le wiki n'en mentionnait presque aucun.

| Dossier | Dernier contenu | Retard |
|---|---|---|
| `md/script/` | guide, 1 476 lignes, 01/11 | environ 1 mois |
| `pdf/script/` | PDF du 01/11 | environ 1 mois |
| `pdf/script_public/` | PDF public daté du 17/10 | antérieur à la révision du 01/11 |
| `scripts/` | modifications jusqu'au 29/11 | — |

Deux descriptions périmées : `wg_auto.sh` (anti-boucle du 29/11) et `zeta_backup_horsgit.sh` (le jeu 6 inclut le document secret du cluster). Constat annexe : `pdf/script/` est exclu de git volontairement, car le guide privé contient les adresses du cluster.

> go

## 2. Mise à jour du guide des scripts

Copie de sécurité, puis : 8 lignes ajoutées au tableau d'ensemble, **section 8f** (diagnostic, observation d'un run, dépôt SITE, outils), `wg_auto.sh` en v3, jeu 6 du hors-git, en-tête et pied de page recalés (1 661 lignes). Statuts honnêtes : syntaxe vérifiée pour tous, exécution seulement pour deux scripts en lecture seule. Le contrôle des skills a révélé **2 dérives** (`riemann-site-check`, `skill-install-audit`).

Trois incidents de génération des PDF, tous causés par mon texte et non par les scripts : un astérisque en prose faisait planter l'ancien générateur ; le générateur public exige « DDNS » une seule fois ; il refuse toute adresse IPv4, boucle locale comprise (remplacée par « localhost »). Résultat : PDF privé et PDF public de 36 pages, contrôle résiduel du public : 0 motif.

## 3. Git : index, commits, pushs (jamais de `--force`)

> go pour le git add des deux PDF et du wiki oubli pas de mettre a jour zeta-script

Le PDF privé n'a pas pu être indexé : `pdf/script/` est ignoré par git, et je n'ai pas forcé (il contient des adresses). Seuls le PDF public et le wiki ont été indexés. Chaque étape de commit puis de push a été validée séparément par « go », « go push » ou « go pour commiter … ».

| Dépôt | Commits poussés dans la journée |
|---|---|
| principal (`Riemann_Lab_IA`) | `1b63978`, `ba3c4b7`, `49ac36a`, `96fcfb0`, `ceedfdc`, `662201b`, `b6d2993` |
| wiki (`master`) | `c17cd7f`, `2e50c4f`, `53e2a39`, `e6cf96c`, `3183e46`, `17c32cd` |

## 4. Relecture du code des scripts modifiés du 01 au 11/11

> go pour relire les scripts du 01 au 11/11

Huit écarts entre le guide et le code, plus deux points mineurs :

| Script | Le guide disait | Le code faisait |
|---|---|---|
| `zeta_run.sh` | lance la v16 | lance la v17 |
| `zeta_distribute.py` | calcul v15, dossiers `v15_…` | v17, dossiers `v17_distribue_…`, test de PC2 en v17 |
| `zeta_distribute.py` | turbo coupé à la fin | services redémarrés, turbo de session conservé |
| `zeta_distribute.py` | vitesses 815 et 138 z/s | débits interpolés selon T (voir section 7) |
| `zeta_run_progress.py` | touches q et d | touche r (rapport capture + PDF) en plus |
| `zeta_sync_pc2.sh` | sources Python et C | V17 : `scripts_v17/`, en-têtes FLINT 3.3.1, compilation provisoire puis échange |
| `zeta_diag_publier.sh` | masque MAC et IP | masque aussi les e-mails |
| `build_pdf_riemann*.sh`, `capture.sh` | — | date française du pied de page ; corps de `capture.sh` dans une fonction |

## 5. Règle de nommage des alias : tout commence par `zeta-`

> go pour corriger les 8 points du guide pendant tu corrige tout les allias de script zeta doit etre prefixe de zeta-xxx corige vpn-off vpn on dans ce sens et voi si ya pas autre desse la liste

Inventaire : hors alias système Debian (`ls`, `grep`, `ll`, `la`, `l`, `alert`), trois alias de scripts n'étaient pas préfixés, et le menu `zeta-script` ne liste que les noms en `zeta-` : ils en étaient exclus.

| Avant | Après |
|---|---|
| `wg-auto` | `zeta-wg-auto` |
| `vpn-on` | `zeta-vpn-on` |
| `vpn-off` | `zeta-vpn-off` |

Le menu a aussi reçu les libellés de 8 alias qui s'affichaient « pas de libellé », puis les trois alias VPN : **70 entrées, 0 sans libellé**, numérotation du guide recalée sur le menu réel (0 écart). Plus tard, sur « go pour renommer zeta_set_bg et zeta_reset_bg », les deux fonctions de couleurs sont devenues `zeta-set-bg` et `zeta-reset-bg` ; `zeta-hp`, `zeta-acer` et `zeta-del` les appellent correctement (aucune fonction n'a été exécutée : elles changent la couleur du terminal). La règle est enregistrée en mémoire.

## 6. Vérification du Guide Run

> go pour vérifier le Guide Run

Le guide est mieux tenu que prévu : les 29 alias cités existent tous, 10 écarts de l'annexe C retestés contre le code sont encore valides. Périmés : D31, E42, E48 et la fiche 2.2 (`zeta_sync_pc2.sh` adapté à la V17 le 05/11), D30 (commité), précision sur E41, nouvel écart E56 (touche r). Passage à la **v0.20** (2 132 lignes, 64 pages, ancien PDF archivé et identique à l'original). Les mesures des fiches n'ont pas été rejouées.

## 7. Une erreur de ma part, corrigée et republiée

En relisant le Guide Run, j'ai constaté que « défauts 1121 et 472 z/s », écrit dans le guide des scripts, était **faux** : ces constantes existent, mais le défaut réel est calculé par une interpolation en ln T entre trois mesures v17.

| T | PC1 (z/s) | PC2 (z/s) |
|---|---|---|
| 1e5 | 1123 | 496 |
| 5e5 | 858 | 173 |
| 1e6 | 506 | 97 |

Valeurs figées hors de [1e5 ; 1e6]. Phrase corrigée, nouveaux PDF, pavé correctif dans le JOURNAL du wiki (fichier append-only). Un `rm -f /dev/null` tapé par erreur a échoué sans effet.

## 8. Deux dérives de skills

> go pour corriger les 2 dérives de skills

Cause : `riemann-site-check` et `skill-install-audit` avaient été modifiés volontairement le 28/11 (rapports en français) sans recalage du manifeste ; `skill-install-audit` passe en v1.1. Correctif : manifeste mis à jour (hashs recalculés avec l'algorithme du script de contrôle ; copie de sécurité). Contrôle ensuite : 0 dérive.

## 9. Les skills dans le compte claude.ai

> go pour relire les skills dans le compte

Relevé dans la copie synchronisée du compte (27 skills) : **13 identiques**, **1 différent** (`riemann-site-check`, le compte porte l'ancienne version) et **6 absents** du compte. Colonne « compte » du manifeste remplie (« — » pour les absents, valeur ignorée par le contrôle) ; le contrôle renvoie de nouveau 1, avec une seule dérive voulue.

> go pour ajouter les 5 skills au compte

Archives `.zip` préparées pour les 5 skills (aucune donnée sensible trouvée). Claude in Chrome **ne peut pas ouvrir** les pages Paramètres / Personnaliser de claude.ai, même après une seconde tentative demandée par hprzeta : l'import est à faire à la main.

> jai mi chech in chrome si ok les 5 zip
> je les ai mis dans le projet skill il falait les mettre ou ?

Réponse : dans **Personnaliser, Skills** du compte, pas dans un projet (règle du manifeste : aucune copie dans les projets) ; à retirer du projet. Deux archives supplémentaires préparées (`skill-install-audit`, `riemann-site-check`). Une vérification n'a rien vu de nouveau dans la copie du compte ; la liste des skills de la session montrait ensuite 5 des 6 nouveaux (pas `grill-me`) : présence constatée, contenus non comparés.

## 10. Bye bye

> ok note sa a faire dans handof met a jour et fait le bybye

Turbo Zêta : **non actif** pendant la session (`TURBO_STATUS=INACTIF` avant et après, aucun état sauvegardé : rien à restaurer ; mesuré). Capture du terminal : **absente** (lancer `capture.sh` avant `claude` la prochaine fois) ; chemin de la capture brute : néant. Handoff du wiki et suivi local `~/riemann_handoff/Handoff.md` mis à jour (copies de sécurité).

**À faire (noté par hprzeta)** : importer 7 archives dans claude.ai (Personnaliser, Skills) ; retirer les 5 fichiers du projet claude.ai ; nouvelle session, dire « vérifie les skills », puis remplir la colonne « compte ».

**Non commité** : la mise à jour du Handoff du wiki et cette archive. **Hors dépôt** : PDF privé du guide, `~/.bashrc`, `~/zeta_colors.sh`. Aucun `git add` sans « go ».

---
*Archive de session · 01/12/2026 · fin de rédaction*
