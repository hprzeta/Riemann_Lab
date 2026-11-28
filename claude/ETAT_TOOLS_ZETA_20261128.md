# ETAT TOOLS ZETA, 28/11/2026

Point de départ du projet claude.ai TOOLS ZETA. Reprend les conversations du 28/11/2026 entre hprzeta, Claude Code (terminal VS Code, PC1) et claude.ai (panneau Chrome).
Secrets masqués : `[API-KEY]`, `[E-MAIL]`.

## Fait

| N° | Fait | Statut |
|---|---|---|
| F1 | Application « traducteur de vidéo EN → FR » écrite par Claude Code : `traduire_video.py` (ligne de commande), `app.py` (page web Flask locale), `audio_mp3.py` (MP3 local) | 🟢 testée |
| F2 | Traduction réelle de la vidéo test : 1107 segments, terminée sans segment resté en anglais, 8 à 10 minutes | 🟢 vu dans Chrome |
| F3 | Lecture à voix haute dans Chrome (voix « Google français »), pause validée par hprzeta | 🟢 |
| F4 | MP3 local (Piper, voix française, hors ligne) : 450 phrases en environ 4 min 30, fichier d'environ 19 Mo, écouté et validé par hprzeta | 🟢 |
| F5 | Compte Console, organisation individuelle, crédits (15,00 $US affichés sur le tableau de bord) | 🟢 vu à l'écran |
| F6 | Clé API `traducteur` créée (espace de travail par défaut, expiration « Jamais ») ; valeur jamais montrée à Claude | 🟢 |
| F7 | Guide débutant `Guide_API_Console_Anthropic.md` (+ PDF) écrit, secrets masqués | 🟢 |
| F8 | Script `installer_alias_tools_zeta.sh` écrit et testé dans un faux dossier personnel (dry-run, installation, idempotence, clé vide) | 🟢 testé ici, pas encore sur PC1 |

## Décisions

| N° | Décision |
|---|---|
| D1 | Projet claude.ai « TOOLS ZETA » ; dossiers locaux `md/tools`, `pdf/tools`, `scripts/tools` sous `~/projet_zeta/` |
| D2 | La clé API vit seulement dans `ANTHROPIC_API_KEY` d'un terminal normal ; jamais dans Claude Code, Git, le wiki, une capture |
| D3 | Clé sans expiration (choix de hprzeta, malgré la recommandation de 7 jours) ; risque accepté |
| D4 | Code de référence copié dans `scripts/tools/traducteur_video/` ; exécution dans `~/traducteur_video` (venv et voix Piper hors dépôt) |
| D5 | Alias `zeta-traducteur` : demande la clé en saisie invisible, ne la garde pas dans le terminal ; alias `zeta-tools` pour aller au dossier des scripts |
| D6 | Un seul guide API, `Guide_API_Console_Anthropic.md`, enrichi au fil du temps ; publié aussi dans le wiki (après « go ») |

## Reste ouvert

| N° | À faire | Qui |
|---|---|---|
| R1 | Vérifier et, si souhaité, désactiver la recharge automatique (vue « activée » sur le tableau de bord) | hprzeta, Console > Paramètres (Facturation) |
| R2 | Lire le coût réel du test dans Console > Dépenses et utilisation | hprzeta |
| R3 | Mettre la clé dans un gestionnaire de mots de passe (elle ne se réaffiche pas) | hprzeta |
| R4 | Correction des noms propres des sous-titres (« Entropic » → Anthropic, etc.), demandée à Claude Code le 28/11/2026 | Claude Code |
| R5 | Exécuter le prompt `PROMPT_CLAUDE_CODE_TOOLS_ZETA_20261128.md` (copie des scripts, alias, wiki, STOP avant commit) | Claude Code |
| R6 | Créer `.claude/rules/tools.md` sur le modèle des règles existantes | Claude Code |
| R7 | Connexion Claude Code : l'avertissement affiché indiquait une expiration dans 3 jours (`/login` pour renouveler) | hprzeta |
| R8 | Revoir l'expiration « Jamais » si la clé est un jour copiée sur une autre machine | hprzeta |

## Non vérifié

- Tarif exact du modèle `claude-fable-5-2` et coût du test.
- État réel de la recharge automatique après les achats.
- Existence d'une limite de dépenses personnalisée dans la Console.
- Exemple Python du guide (niveau 5) : non exécuté.

## Pistes futures

Correction des noms propres, autres langues cibles, voix calée sur les horodatages, accès sans clé longue durée (options « Aucune clé requise » de la Console).

---
*Mis à jour le 2026-11-28 — 55 lignes*
