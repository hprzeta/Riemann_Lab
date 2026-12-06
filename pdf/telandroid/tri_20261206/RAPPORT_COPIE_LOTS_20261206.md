# RAPPORT — ZETA-TELANDROID — copie brute de CaptureLot2 et ScrennLot3 (06/12/2026)

> Exécutant : Claude Code sur PC1, téléphone en MTP (écran déverrouillé). Prompt : `PROMPT_TELANDROID_LOTS_20261206`. Copie brute seulement : aucun tri, aucune fiche, aucun visionnage ; aucun nom de média affiché ni écrit. Téléphone en lecture seule, jamais `--delete`. Claude in Chrome non nécessaire (aucune page web). Aucun commit, aucun push.
> Rappel : le dossier du téléphone s'appelle `DCIM/ScrennLot3` (un seul « e » après « r », deux « n »). Il est copié dans `brut/ScreenLot3/` (alias dans le script).

## Réponses (une ligne chacune)

- **Copie** : 163 fichiers copiés, 0 échec, 0 disparu ; 3 contenus déjà connus non recopiés (`doublon_sha256`). `CaptureLot2` : 33 fichiers (22 Mo). `ScrennLot3` : 130 copiés sur 133 (839 Mo).
- **R28** : **garde sha256 exercée sur données réelles, 3 doublons détectés** ; aucun fichier de `brut/` ne correspond à ces 3 lignes. R28 est fermé.
- **R32** : les 2 lignes manquantes de `ScreenLot2` sont identifiées (lignes 2069 et 2072 de l'ancienne numérotation, 1054 et 1057 aujourd'hui). Leurs contenus existent déjà en local (`brut/CaptureLot1` et dossiers thématiques) et les 2 fichiers sont **toujours sur le téléphone** (`DCIM/ScreenLot2` : 114). Rien n'a été restauré. **Option A choisie par hprzeta puis appliquée** (voir « R32 : option A appliquée » plus bas) : les 2 lignes sont passées à `supprime_local`.
- **Numérotation** : le script a trié le registre ; 1 162 anciennes lignes ont changé de numéro (contenu inchangé) ; table de correspondance dans l'ETAT, section 13.

## Tableau de validation

| Étape | Contrôle | Résultat | Statut |
|---|---|---|---|
| 0 | Dézippage sans écrasement (2 fichiers) | `tel_lots_20261206/` créé | 🟢 |
| 2.2 | État AVANT conforme (registre, `brut/`, `ScreenLot2` = 112, `sync.log` 8 lignes) | conforme | 🟢 |
| 2.3 | Sauvegardes avant modification | registre, script, `sync.log` : copies identiques (`cmp`) | 🟢 |
| 3.1 | Montage MTP | actif | 🟢 |
| 3.2 | Comptage des deux dossiers | `CaptureLot2` 33 `.jpg` ; `ScreenLot3` introuvable (STOP), le vrai nom est `ScrennLot3` : 133 `.mp4` | 🟡 |
| 3.3 | Lecture du script | alias nécessaire pour `ScrennLot3` ; nouvelles lignes en `présent` | 🟢 |
| 3.4 | R32 (lecture seule) | 2 lignes identifiées, contenus présents ailleurs en local | 🟢 |
| 4.1 | Correctif `LOTS` + alias (sur « go correctif » puis « go alias ») | `bash -n` OK ; `local_pour` et garde testés | 🟢 |
| 4.2 | `--dry-run` | 166 vus, 163 nouveaux, 3 doublons, 861 Mo, rien écrit | 🟢 |
| 5.1 | Copie réelle (sur « go copie »), tmux `zeta_android` | code 0, 21:15:28 à 21:16:15 | 🟢 |
| 5.2 | Contrôles de copie | tailles et sha256 : 163/163 ; 0 `.part` ; CRLF 100 % ; anciennes lignes inchangées **en contenu** (mais 1 162 ont changé de numéro : le script a trié le registre, voir plus bas) | 🟡 |
| 5.3 | R28 | garde exercée (3 doublons), aucun fichier correspondant dans `brut/` | 🟢 |
| 5.4 | Statut des nouvelles lignes | `présent` (163) et `doublon_sha256` (3) ; aucun `copie` ; `theme` et `sensible` vides | 🟢 |
| 5.5 | Téléphone recompté | identique à 3.2 ; rien écrit, rien supprimé | 🟢 |
| 6.1 | État APRÈS | lots anciens inchangés ; `ScreenLot2` = 112 ; registre = ancien + 166 lignes | 🟢 |

## Étape 3.2 et alias

- `ScreenLot3` et `ScreennLot3` : « Fichier introuvable » sur le téléphone. Le dossier réel est **`DCIM/ScrennLot3`** (133 `.mp4`, 846,3 Mo, sans sous-dossier).
- Alias dans `sync_zeta_android.sh` : `SOURCES = {"CaptureLot2": "CaptureLot2", "ScreenLot3": "ScrennLot3"}` ; `LOTS = ["CaptureLot2", "ScreenLot3"]` ; `local_pour` traduit le nom du téléphone en nom local. Le registre garde le vrai chemin d'origine (`…/DCIM/ScrennLot3/…`).
- **`ScreenLot2` retiré de `LOTS`** (demande de hprzeta) : la détection des disparus ne couvre que les deux nouveaux lots, donc aucune ligne existante ne peut passer en `disparu_du_tel`. À remettre dans `LOTS` si ce lot doit être resynchronisé un jour.
- Tests (chemins fictifs, sans téléphone) : `CaptureLot2` et `ScrennLot3` acceptés ; `ScreenLot3`, `ScreenLot2`, `ScreenLot1`, `CaptureLot1`, `ScreennLot3` refusés (code 1 depuis `local_pour`) ; la garde de configuration sort en code 4 pour un lot ancien dans `LOTS`, un alias vers un lot ancien ou un lot sans alias.

## Avant / après

| Mesure | Avant | Après |
|---|---|---|
| Registre : lignes (avec en-tête) | 2 133 | **2 299** (+166) |
| Registre : fins de ligne | 100 % CRLF | 100 % CRLF (2 299 / 2 299) |
| Statut `présent` | 2 113 | 2 276 (+163) |
| Statut `supprime_local` | 19 | 19 |
| Statut `doublon_sha256` | 0 | 3 |
| Statut `copie` | 0 | 0 |
| Préfixe sha256 du registre | `a7dbd1fe` | `2d80917b` (attendu : le fichier a grandi) |
| `brut/ScreenLot1` | 956 | 956 |
| `brut/CaptureLot1` | 1 043 | 1 043 |
| `brut/ScreenLot2` | 112 | 112 |
| `brut/CaptureLot2` | n'existait pas | **33** |
| `brut/ScreenLot3` | n'existait pas | **130** |
| Fichiers `.part` | 0 | 0 |
| Boîte à idées : dossiers / médias | 82 / 460 | 82 / 460 |
| `sync.log` : lignes | 8 | 12 (+4 lignes de cette copie) |
| Téléphone : `CaptureLot2` / `ScrennLot3` / `ScreenLot2` | 33 / 133 / 114 | 33 / 133 / 114 |

## Détail des contrôles de copie (5.2)

- Registre : 2 132 lignes de données avant, 2 298 après ; **0 ligne ancienne modifiée ou absente** (comparaison ligne à ligne avec `.registre.csv.bak-20261206-avant-lots`).
- 166 nouvelles lignes : `CaptureLot2` 33, `ScrennLot3` 133 ; statuts `présent` 163 et `doublon_sha256` 3 ; colonnes `theme` et `sensible` vides sur les 166 (le tri n'est pas fait).
- 163 fichiers copiés : taille locale = taille du registre = taille du téléphone (163/163) ; sha256 local = sha256 du registre (163/163) ; sha256 local = sha256 relu sur le téléphone en flux (163/163) ; 0 absent du disque.
- Disque : 553 Go libres avant la copie.

## R28 — détail

3 lignes `doublon_sha256` (lignes de registre 2193, 2223 et 2276). Pour chacune : `chemin_local` vide, `copie_locale = non`, aucun fichier de même nom ni de même contenu dans `brut/CaptureLot2` ou `brut/ScreenLot3`. Contenu déjà connu : deux fois depuis l'ancien lot `Camera` (aujourd'hui `ScreenLot1`), une fois depuis `ScreenLot2`. Conclusion : *garde exercée sur données réelles (3 doublons)*.

## R32 — détail (lecture seule)

- 114 lignes de registre ont pour origine `DCIM/ScreenLot2`, toutes `présent` : 64 pointent vers `boite_a_idee/` (liens de la boîte), 50 vers `brut/ScreenLot2`. C'est l'explication du « 50 » du rapport de vérification du 06/12.
- 2 lignes pointent vers un fichier absent (numéros de l'ancienne numérotation, avant le tri du registre ; actuels : 1054 et 1057) :

| Ligne | `theme` | `sensible` | Taille | `date_modif` | sha256 | Exemplaire identique en local |
|---|---|---|---|---|---|---|
| 2069 | `autre` | `oui` | 442 342 | 1795103014 | `e46485a9` | oui : `autre/`, `brut/CaptureLot1` |
| 2072 | `ia` | `non` | 485 546 | 1795158291 | `812a8cfd` | oui : `ia/`, `boite_a_idee/`, `brut/CaptureLot1` |

- Les exemplaires de `brut/CaptureLot1` ont le même nom d'origine, le même sha256 et la même date de modification. Hypothèse non prouvée : ces deux doublons de contenu ont été retirés de `brut/ScreenLot2` le 28/11 à 17:15.
- `DCIM/ScreenLot2` compte toujours 114 fichiers (21 `.jpg`, 93 `.mp4`) : les deux fichiers sont donc encore sur le téléphone.
- **Option A** (retrait volontaire, lignes à `supprime_local`) ou **option B** (recopie depuis le téléphone, qui aurait créé des doublons de contenu) : hprzeta a choisi **A**, appliquée plus bas.

## R32 : option A appliquée (06/12, nuit)

- Seule la colonne `statut` change, sur 2 lignes du registre (actuelles **1054** et **1057**, repérées par sha256 `e46485a9` et `812a8cfd`, taille et `date_modif`), après vérification de l'origine `ScreenLot2`, du statut `présent` et de l'absence du fichier. Comparaison octet par octet avec la sauvegarde `.registre.csv.bak-20261206-avant-R32A` : 2 lignes différentes, 1 colonne chacune ; CRLF 2 299 / 2 299.
- Statuts après : 2 274 `présent`, **21 `supprime_local`**, 3 `doublon_sha256`, 0 `copie`. `brut/`, boîte à idées et téléphone inchangés.
- Harmonisation de `copie_locale` (go de hprzeta, juste après) : `oui` → `non` sur les mêmes 2 lignes (colonne seule), comme les 19 anciennes `supprime_local` ; comparaison octet par octet avec `.registre.csv.bak-20261206-avant-copielocale` : 2 lignes différentes, 1 colonne chacune ; les 21 `supprime_local` ont désormais `copie_locale = non`.
- Non modifié : `theme`, `sensible`, `chemin_local`. Les autres exemplaires de ces contenus restent `présent`.

## Numérotation du registre : le tri du script (à connaître)

- Le script écrit le registre **trié par `chemin_origine`** ; l'ancien fichier ne l'était pas. Contenu : 0 ancienne ligne modifiée. Numéros : **1 162 des 2 132 anciennes lignes ont changé de numéro**. Le contrôle « lignes existantes inchangées » du 5.2 portait sur le contenu ; l'ordre n'avait pas été comparé.
- Correspondance (ancien → actuel) des numéros cités dans l'ETAT du 28/11 : 790 → 790 ; 2027 → 1012 ; 2069 → 1054 ; 2072 → 1057 ; 2098 → 1083 ; 2105 → 1090 ; 2108 → 1093 ; 2116 → 1101 ; 2119 → 1104. Les lignes 2193, 2223 et 2276 (R28) sont déjà dans la numérotation actuelle.
- Retrouver une entrée par `chemin_origine`, taille et `date_modif` (ou sha256), jamais par son numéro.

## Changements de cette session (horodatés)

| Heure (06/12) | Action | Chemin |
|---|---|---|
| ≈ 21:06 | Dézippage sans écrasement | `src/ia/prompts/tel_lots_20261206/` |
| ≈ 21:07 | 3 sauvegardes (registre, script, journal) | `zeta_android/` : `.registre.csv.bak-20261206-avant-lots`, `scripts/sync_zeta_android.sh.bak-20261206`, `sync.log.bak-20261206-avant-lots` |
| ≈ 21:12 | Correctif `LOTS` (« go correctif ») puis alias `ScrennLot3` (« go alias ») | `zeta_android/scripts/sync_zeta_android.sh` (4 blocs) |
| 21:14 | `--dry-run` (rien écrit) | — |
| 21:15:28 à 21:16:15 | Copie réelle : 163 fichiers, 166 nouvelles lignes de registre, 4 lignes de journal | `brut/CaptureLot2/`, `brut/ScreenLot3/`, `.registre.csv`, `sync.log` |
| 21:16:15 | Sauvegarde automatique du registre par le script | `.registre.csv.bak-20261206` (copie de l'état d'avant la copie) |
| ≈ 21:20 | Rapport, PDF, handoff, copies `.md` | `pdf/telandroid/tri_20261206/` |
| ≈ 21:30 | Sauvegarde, puis option A : 2 lignes du registre, colonne `statut` seule | `zeta_android/.registre.csv` ; copie `.registre.csv.bak-20261206-avant-R32A` |
| ≈ 21:40 | Sauvegarde, puis harmonisation de `copie_locale` (`oui` → `non`) sur les 2 lignes de R32, colonne seule | `zeta_android/.registre.csv` ; copie `.registre.csv.bak-20261206-avant-copielocale` |
| ≈ 21:35 (puis rafraîchi après l'harmonisation) | ETAT (section 13 et ajustements), rapport et handoff des lots mis à jour, PDF régénéré, copies `.md` rafraîchies dans `A_DEPOSER/` | `pdf/telandroid/`, `tri_20261206/` ; sauvegardes `…bak-20261206-R32A` |

Non modifiés : lots anciens, `ScreenLot2`, boîte à idées, dossiers thématiques, ETAT, rapport et handoff de vérification du matin, téléphone.

## Restent ouverts (décision de hprzeta)

- Tri thématique des deux nouveaux lots et rattachement à la boîte à idées : prompt séparé.
- Le prompt annonçait « ScreenLot3 » : le nom réel est `ScrennLot3` ; à corriger dans les prochains prompts.

---
*Mis à jour le 2026-12-06 — 122 lignes*
