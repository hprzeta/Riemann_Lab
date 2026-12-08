# ~/projet_zeta/CLAUDE.md — Contexte projet Riemann_Lab
> **Fichier :** CLAUDE.md - **Dossier :** racine repo (`~/projet_zeta/`)
> **Branche :** Riemann_Lab_C (source) -> sync main - IA - Test - **Auteur :** hprzeta - **MAJ :** 2026-12-08

---

## ⚠️ Principe de ce fichier

Ce `CLAUDE.md` ne contient **que des règles permanentes** (langue, formules, conventions,
sécurité). **Aucun état de session ici.** L'état courant, l'historique et la stack vivent dans :

| Fichier | Rôle |
|---|---|
| `Riemann_Lab.wiki/Handoff.md` | ⭐ État courant + prochaine action (lu à chaque reprise) |
| `Riemann_Lab.wiki/JOURNAL.md` | Historique daté (append-only, non lu par défaut) |
| `Riemann_Lab.wiki/STACK.md` | Branches, matériel, outils, roadmap |

> En début de session : **lire `Handoff.md`**, pas ce fichier (chargé automatiquement).
> Ne jamais recopier l'état du Handoff ici.

---

## 📍 Mécanisme « point projet »

Sur demande **« point projet »** / **« où en est-on »** : lire
`~/riemann_handoff/Handoff.md` (local, hors repo) et afficher **tel quel** le bloc
entre `<!-- PROMPT_REPRISE_DEBUT -->` et `<!-- PROMPT_REPRISE_FIN -->`, puis résumer
l'état en 3 lignes (version pipeline, dernier commit, prochaine action). **Ne rien
exécuter sans OK explicite de hprzeta.**

En fin de session : mettre à jour ce bloc `PROMPT_REPRISE` de
`~/riemann_handoff/Handoff.md` avec la prochaine action réelle.

---

## Projet

Plateforme de recherche sur la fonction zêta de Riemann et l'Hypothèse de Riemann (HR).
Trois axes : **numérique** (calcul des zéros), **mathématique** (théorie), **analytique**.
Long terme (Objectif 2) : agent IA autonome de recherche mathématique.

**Dépôt :** `hprzeta/Riemann_Lab` · **Mail :** `hprzeta@protonmail.com`

---

## 🤖 Gestion autonome du contexte — RÈGLES OBLIGATOIRES

Surveiller en permanence le pourcentage affiché en bas :
`XX% · YYmin restantes · ZZ% until auto-compact`

| Seuil | Action automatique SANS attendre d'instruction (aucune commande git d'écriture) |
|---|---|
| **50 %** | Écrire un point de passage local `md/session_checkpoint_AAAAMMJJ.md` (dossier hors git) |
| **70 %** | Montrer `git status` et proposer « go commit » puis « go push » |
| **80 %** | Arrêt complet — ne plus lancer de nouvelles tâches |
| **"11 % until auto-compact"** | STOP immédiat — rapport court dans le Handoff local |

**Auto-compact** = résumé automatique de l'historique quand le contexte est plein.
Imparfait → risque d'oublier des contraintes. Écrire le point de passage AVANT ;
**aucun commit ni push sans « go »**, quel que soit le seuil.

**Runs longs :** jamais T>300 si contexte > 40 % · jamais T=10000 dans une session de dév ·
préférer plusieurs petites sessions à une longue.

---

## Règles de communication

- Toujours répondre en **français**
- Formules en **LaTeX** (KaTeX — voir ci-dessous)
- Code **commenté ligne par ligne**
- Distinguer : théorème prouvé / conjecture / heuristique / intuition
- Réponse directe d'abord, puis détails

---

## ⚠️ Règles KaTeX — CRITIQUES

Le wiki GitHub et `docs/index.html` utilisent **KaTeX** (pas MathJax).

| ❌ INTERDIT | ✅ CORRECT |
|---|---|
| `\operatorname{Re}` | `\text{Re}` |
| `\operatorname{Im}` | `\text{Im}` |
| `\operatorname{...}` | `\text{...}` |

Délimiteurs : `$...$` inline · `$$...$$` display — wiki ET `index.html`.

---

## ⚠️ Formules critiques — SOURCE CANONIQUE (ne jamais se tromper)

> Ces formules sont la **référence unique** du projet. Les fichiers `CLAUDE.md` locaux
> (optimisation, c_modules) pointent ici plutôt que de les recopier.

### N(T) — Riemann-von Mangoldt (EXACTE)
```
N(T) ≈ T/(2π) · ln(T/2πe)      ← le 'e' dans 2πe est OBLIGATOIRE
```
Sans le `e` : sous-estimation de 64 % à T=100 000 (49 346 au lieu de 138 067).

### STEP adaptatif
```python
STEP = min(2 * math.pi / (5 * math.log(T_MAX / (2 * math.pi))), 0.02)
```

### θ(t) asymptotique (Stirling — valide t ≥ 20)
```
θ(t) = (t/2)·ln(t/2π) − t/2 − π/8 + 1/(48t) + 7/(5760t³) − 31/(80640t⁵)
```

### Z(t) — formule de Hardy optimisée
```
Z(t) = cos(θ)·Re[ζ(½+it)] − sin(θ)·Im[ζ(½+it)]    ← 1 seul appel zeta()
```
**NE PAS** utiliser `Re(ζ(½+it))` seul comme détecteur → faux positifs (rotation de phase).

### Illinois — affinage (sécante modifiée)
```python
findroot(lambda x: Z_fast(float(x), dps=35), (t_a, t_b),
         solver="illinois", tol=1e-12, maxsteps=80)
```

### Précision adaptative (règle v3)
| Opération | dps |
|---|---|
| θ(t) asymptotique | float64 natif |
| Détection signe Z | 25 |
| Affinage Illinois | 35 |
| Validation/publication | 50 |

### Seuil Illinois C (voie B)
```python
T_SEUIL_ILLINOIS_C = 300.0
# t < 300  → N < 7 termes RS → mpmath fallback légitime (~87 zéros sur 10142)
# t ≥ 300  → N ≥ 7 termes RS → Illinois C pur fiable
```

### Visualisation — règle absolue
```python
plt.savefig("fichier.png", dpi=150)
plt.close()    # TOUJOURS — jamais plt.show() en production (bloquant)
```

### Leçon durable — biais Z_mpfr (voie B)
Le biais Z_mpfr (~1e-3) **n'est pas un bug** : limitation structurelle de RS tronquée à
C0+C1 (précision max ~1e-3). Solution : wrapper `mpmath.siegelz`.
`mpc_zeta` est **ABSENT** de libmpc 1.3.1 — ne pas chercher à l'utiliser.

---

## Structure du projet

```
~/projet_zeta/
├── zeta_env/                         # venv Python 3.12
├── src/calculs/optimisation/         # code production
│   ├── compute_zeros_v2.py           # référence (21h) — NE PAS MODIFIER
│   ├── compute_zeros_v3.py           # orchestrateur Phase 0
│   ├── compute_zeros_v4.py           # Phase C hybride — NE PAS MODIFIER
│   ├── compute_zeros_v5.py           # Voie B — Illinois_C pur 100% — NE PAS MODIFIER
│   ├── compute_zeros_v4_1.py         # détection Z_vect_correct + 4 workers (actif)
│   ├── theta_rapide.py · riemann_siegel.py · riemann_siegel_batch.py
│   ├── parallel_scanner.py · turing_validation.py
│   └── c_modules/                    # Phase C (libmpfr) — voir son CLAUDE.md
├── src/ia/prompts/                   # prompts Claude Code
├── docs/                             # GitHub Pages + rapports
├── .mcp.json                         # MCP GitHub — JAMAIS commité (.gitignore)
├── CLAUDE.md                         # ce fichier ⭐
└── Riemann_Lab.wiki/                 # wiki cloné (master) — Handoff/JOURNAL/STACK
```

---

## Stack technique

| Lib | Usage | Note |
|---|---|---|
| `mpmath` | zêta haute précision, Illinois, loggamma | Cœur du calcul |
| `numpy` | Z(t) vectorisé, détection signes | CPU batch |
| `cupy` | Z(t) GPU (GTX 960M, CUDA 12.2) | `cupy-cuda12x` |
| `multiprocessing` | 4 workers (pas joblib) | Fork-safe |
| `libmpfr` | PREC=170 bits dans illinois_mpfr.c | Phase C |
| `libmpc` | v1.3.1 — `mpc_zeta` ABSENT | Ne pas utiliser |

> **Exclu :** SageMath, outils propriétaires. · **Pas de `joblib` avec `mpmath`** (GMP non
> thread-safe). · **`mpc_zeta` absent** dans libmpc 1.3.1 → wrapper mpmath.

---

## Matériel

| Composant | Valeur |
|---|---|
| CPU | Intel Core i7-7500U, 2 cœurs / 4 threads |
| RAM | 16 Go (depuis le 25/07/2026) + 16 Go de swap |
| GPU | NVIDIA GTX 960M — 4 GB VRAM, CUDA 12.2 |

**Activation GPU :** `sudo prime-select nvidia && sudo reboot`

---

## 🤝 Règles propres au projet — audit, sauvegardes, mesures

- **Audit avant push** : relire les lignes ajoutées et chercher `duckdns`, `PRIVATE KEY`, `ghp_`, `github_pat`, `api key`, `token=`, `passw=`, adresses MAC, IPv4/IPv6, e-mails. **Jamais `--force`.** Si un push est refusé : s'arrêter et montrer l'erreur complète.
- **`src/ia/prompts/` est LOCAL ONLY** : ne jamais `git add` / commit / push ce dossier (prompts Claude Code, identifiants réseau) ; sauvegarde dans `~/backup_prompts_ia`. Dossier ignoré par `.gitignore` sur les 4 branches.
- **Copie `.bak-AAAAMMJJ`** avant toute modification de script.
- **`sensors`** : seule la **première valeur en °C** d'une ligne est la mesure ; ignorer `high`, `crit`, `hyst` (une moyenne a déjà été faussée ainsi).
- **rclone sur PC3** : toujours le chemin complet `~/bin/rclone` (compte de sauvegarde, v1.73.5) ; le `/usr/bin/rclone` (v1.74.3) plante en 32 bits.
- **`zeta-backup-status`** : « aucun fichier » signifie « rien de nouveau à copier », pas forcément une panne.
- **Écriture des `.md`** : utiliser l'outil Write ou un heredoc protégé (`<<'EOF'`), jamais `<<EOF` : `$$` est développé en PID (bug du 14/11).
- **Réponses recommandées chiffrées (D20, 22/11/2026)** : toute réponse recommandée contenant un chiffre (estimation, durée, taille, coût…) qui n'a pas été mesuré ou vérifié porte la mention « *non vérifiée* ». Vaut pour tous les skills, en particulier `grilling` / `grill-me`, dont la copie reste identique à l'amont : la règle vit ici, pas dans le skill.
- **`using-superpowers` désactivé (28/11/2026, décision hprzeta)** : le skill `superpowers:using-superpowers` (injecté par le hook de démarrage du plugin) est ignoré dans ce projet. Ne pas invoquer un skill « avant toute réponse » ; les points d'arrêt (STOP, « go », « go commit », « go push ») priment. Autres skills superpowers retenus : `systematic-debugging`, `test-driven-development`, `verification-before-completion`, `writing-skills` ; `brainstorming` et `writing-plans` seulement sur demande explicite.

---

## Workflow Git

```bash
source ~/projet_zeta/zeta_env/bin/activate
export PYTHONPATH="${PYTHONPATH}:${HOME}/projet_zeta/src"

git checkout Riemann_Lab_IA    # Python, wiki, docs ⭐
git checkout Riemann_Lab_C     # Phase C (Illinois en C)

# Wiki (dépôt séparé — TOUS les .md de suivi vont ici)
cd ~/projet_zeta/Riemann_Lab.wiki/ && git push origin master

# Conventions commits
# feat(phase-c): ... · fix(z_function): ... · docs(handoff): ... · wip: checkpoint auto HHMM
```

⚠️ **Handoff/JOURNAL/STACK vont dans le wiki, jamais dans le repo de code.**
⚠️ **Les `CLAUDE.md`, eux, vivent AVEC le code** (repo `Riemann_Lab_*`), pas dans le wiki.
⚠️ **Avant tout `git add -A` : `git status` + `grep mcp .gitignore`.**

---

## ⚠️ Règle run obligatoire — SCRIPTS TURBO (cycle de vie par SESSION, MAJ 2026-10-16)

Le turbo est activé **une fois au début de chaque session** et reste actif entre les runs ; il est
restauré **uniquement au « bye bye »**. Ne jamais lancer `compute_zeros_*.py` directement — utiliser
`scripts/zeta_run.sh`.

| Moment | Action | Script |
|---|---|---|
| Ouverture d'une session dans `projet_zeta` | automatique (hook `SessionStart`, `.claude/settings.local.json`, local, non versionné) | `scripts/zeta_session_turbo.sh start` → `zeta_turbo_on.sh` |
| Chaque gros run | arrêt pendant le run des services de la liste `SERVICES` de `zeta_turbo_on.sh` (**11** : `cups-browsed` (avant `cups`, il en dépend), `cups`, `ModemManager`, `NetworkManager-wait-online`, `snapd`, `packagekit`, `apt-daily`, `apt-daily-upgrade`, `fwupd`, `whoopsie`, `kerneloops` ; seuls ceux qui sont actifs sont arrêtés), puis redémarrage ; le turbo CPU **reste** | `zeta-run T` → `zeta_turbo_on.sh --services` … `zeta_turbo_off.sh --services` |
| « bye bye » | **1ʳᵉ étape garantie**, avant l'archive PDF : restaure l'état initial réel, vérifie, rapporte | `scripts/zeta_session_turbo.sh end` → `zeta_turbo_off.sh` |
| À tout moment | état réel, lecture seule, sans sudo | `scripts/zeta_turbo_status.sh` (`TURBO_STATUS=ACTIF/INACTIF/DERIVE/INVALIDE`) |

**Garanties des scripts (`zeta_turbo_on.sh` / `zeta_turbo_off.sh`, tests : `tests_turbo/`)**
- **Idempotents** : un 2ᵉ `on` ne réécrit jamais la sauvegarde initiale (il ré-affirme seulement le turbo,
  utile si `power-profiles-daemon` l'a défait : `status` affiche alors `DERIVE`).
- **Restauration exacte** de l'état d'avant la 1ʳᵉ activation (gouverneur + EPP de **chaque** CPU, swappiness) —
  jamais un `powersave` supposé ; un turbo déjà actif avant la session reste actif.
- **Rien n'est déclaré actif sans relecture de l'état réel** ; une anomalie donne « TURBO: PARTIEL » (code 4)
  ou « RESTAURATION INCOMPLÈTE » (code 5, état conservé pour réessayer). Le boost matériel
  (`intel_pstate/no_turbo`) n'est **jamais modifié**, seulement rapporté.
- Réglages **de session** : gouverneur `performance` + `vm.swappiness=10`. Les services ne sont arrêtés que
  pendant les gros runs (`--services`).
- État dans `/run/zeta_turbo/state` (root:adm, 0640, tmpfs), verrou `flock`.
- **Arrêt brutal / session abandonnée** : l'état reste dans `/run`, `sudo scripts/zeta_turbo_off.sh` restaure
  correctement. **Redémarrage** : `/run` est vidé et le système revient à ses valeurs par défaut (rien à
  restaurer). **Aucune restauration automatique après un crash** n'est implémentée.
- Une seule session Zêta à la fois : le premier « bye bye » restaure pour tout le système.
- Secours : état manquant alors que `performance` est actif → `sudo scripts/zeta_turbo_off.sh --force-defaults`
  (remet seulement `powersave` ; EPP, swappiness et services non touchés).

**Droits.** `sudo` sans mot de passe est configuré pour `zeta_turbo_on.sh` et `zeta_turbo_off.sh` (arguments
inclus). Ces fichiers sont dans un dossier **modifiable par l'utilisateur** et s'exécutent en root : toute
modification est donc exécutée en root. **Durcissement recommandé (action root)** : copies `root:root` 0755
dans `/usr/local/sbin/zeta_turbo_on` et `zeta_turbo_off`, et règle sudoers pointant sur ces chemins ;
`zeta_session_turbo.sh` les utilise automatiquement dès qu'elles existent et ne sont pas modifiables par
d'autres. Après chaque changement des scripts du dépôt, recopier les deux fichiers.

```bash
zeta-run 100000                      # services arrêtés pendant le run ; turbo CPU conservé ensuite
scripts/zeta_turbo_status.sh         # où en est-on ?
sudo scripts/zeta_turbo_on.sh        # (re)mettre le turbo à la main, idempotent
sudo scripts/zeta_turbo_off.sh       # restaurer à la main (équivalent du « bye bye »)
```

---

## 📘 Guide de run — fichier UNIQUE (règle permanente, 2026-11-05)

- Source qui fait foi : `md/Guide_Run_Zeta.md` (le `.md` prime). PDF : `pdf/Guide_Run_Zeta.pdf` (même nom que le `.md`, sans suffixe de date), **même nom** à chaque régénération.
- À chaque avancée du projet : mettre à jour le `.md` (étiquettes mesuré / guide / déduit / à tester / rapporté / vérifié, pied de page avec `wc -l` réel), puis régénérer le PDF depuis le `.md` (Python/ReportLab, contrôle `pdftotext`).
- Aucune autre copie du guide hors `md/archive/` et `pdf/archive/` (jamais de suppression, on archive).
- `md/` est dans `.git/info/exclude` (décision 05/11) : le guide `.md` reste LOCAL ; seul `pdf/Guide_Run_Zeta.pdf` est commité. `pdf/archive/` n'est pas commité. Aucun `git add` sans validation explicite.

---

## 🗂️ Mises à jour du site — dossier unique `pdf/site/` (règle permanente, 2026-11-11)

- Chaque mise à jour du site (`docs/index.html`) et/ou du wiki ouvre un dossier daté **`pdf/site/maj_site_AAAAMMJJ/`** (date du jour de la mise à jour). C'est là, et nulle part ailleurs, que se range le dossier de livrables : jamais à la racine du dépôt, jamais dans `docs/` (réservé au site publié), jamais dans une branche `ops/*`.
- Contenu type : `MAJ_SITE_ZETA_AAAAMMJJ_HHMM.pdf` (récapitulatif horodaté : tableau `page | ligne in | ligne out | date heure`, ajouts en vert, suppressions en rouge, captures avant/après en annexe), `ERREURS_NON_CORRIGEES_AAAAMMJJ.md` (points non corrigés, rechargeable par Claude Code) et `captures/`. Une seule version à jour du PDF par dossier : les versions intermédiaires du même jour sont remplacées.
- Historique : `maj_site_20260912/` (récapitulatif wiki et corrections KaTeX du 12/09/2026) et `maj_site_20261111/` (mise à jour V17 du 11/11/2026).
- Dépôt : branche `Riemann_Lab_IA` uniquement (convention `pdf/<sujet>/`), sans cherry-pick sur les autres branches. Audit avant commit (IP, MAC, clés, tokens, e-mails) ; captures de pages publiques seulement ; les listes matériel `~/zeta_inventaire/MATERIEL/` restent privées et n'entrent jamais dans ce dossier.
- Dépôt dans le projet claude.ai « SITE ZETA » : manuel (glisser-déposer par hprzeta, après suppression des anciennes versions du même fichier).
- Aucun `git add` / commit / push sans validation explicite de hprzeta.
- **Claude in Chrome toujours ouvert sur la page modifiée (règle du 11/11/2026)** : pour toute modification du site (`docs/index.html`, animations, pages du wiki), ouvrir Claude in Chrome sur la page en question pour que hprzeta voie le changement (aperçu local avant commit, page en ligne après push). Aucune modification du site sans Claude in Chrome activé.

---

## Fichiers de contexte (cascade Claude Code)

| Fichier | Portée |
|---|---|
| `~/.claude/CLAUDE.md` | Global léger — tous projets (local only) |
| `~/projet_zeta/CLAUDE.md` | ⭐ Ce fichier — contexte projet |
| `src/calculs/optimisation/CLAUDE.md` | Règles Illinois, ctypes, précision |
| `src/calculs/optimisation/c_modules/CLAUDE.md` | C : PREC=170, libmpfr, Makefile |

---

## Références

- LMFDB : https://lmfdb.org/zeros/zeta/
- Titchmarsh §4.12 · Turing 1953 · Odlyzko-Schönhage 1988 (liens dans `STACK.md`)

---

## Prochaines priorités

> 📍 **Voir `Handoff.md` → section « REPRENDRE ICI ».** Ne pas dupliquer la liste ici
> (elle change à chaque session ; ce fichier doit rester stable).

---
*CLAUDE.md - racine - source Riemann_Lab_C (sync 4 branches) - hprzeta - Mis à jour le 2026-12-08 — 331 lignes*
