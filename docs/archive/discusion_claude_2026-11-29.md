# Archive de session, 29/11/2026

Deux sessions le même jour, fusionnées ici (règle « un fichier par jour ») : **Partie A** (nuit, TOOLS ZETA, déjà archivée) et **Partie B** (jour et soir, tunnel WireGuard distant O12 et document secret du cluster).

Turbo Zêta : RESTAURÉ (vérifié : 4 CPU à leur gouverneur initial (cpu0=powersave), swappiness 10).

Capture brute : absente pour la partie B (aucun processus *script* parmi les ancêtres du terminal ; à lancer avant *claude* la prochaine fois). Un export de la session du matin existe : *claude-traitement-journalier/session_20261129_0238_jsonl.md*.

## Partie A. Nuit : TOOLS ZETA, étape 8 du guide API Console Anthropic

Session TOOLS ZETA : alignement de l'étape 8 du guide API Console Anthropic (contenu repris tel quel de l'archive de 00h50).

### A1. Instruction reçue

> Dézippe ALIGNEMENT_GUIDE_ETAPE8_20261129.zip depuis ~/Téléchargements dans /home/riemann/projet_zeta/src/ia/prompts, lis PROMPT_ALIGNEMENT_GUIDE_ETAPE8_20261129.md, puis exécute-le étape par étape. Respecte les STOP : attends mon « go commit » puis mon « go push ». Jamais --force.

Le prompt demandait de passer de 🟡 à 🟢 la phrase de l'étape 8 (lancement par l'alias de traduction) dans trois copies du guide : le `.md` local, le PDF du dépôt et la page du wiki. Rien d'autre ne devait changer.

### A2. État avant (lecture seule)

| Copie | Constat |
|---|---|
| `.md` local | phrase 🟡 d'origine, 424 lignes |
| Wiki (clone local) | même phrase, 424 lignes |
| PDF du dépôt | même phrase, 12 pages |
| Page wiki en ligne | ancienne phrase encore visible dans Chrome |

Aucun écart avec le texte attendu : pas de STOP de diagnostic.

### A3. Correctifs

- Sauvegardes `.bak-20261129` et anciennes versions rangées dans `md/archive/` et `pdf/archive/` (suffixe « avant_etape8 »).
- `.md` : une seule ligne changée (la 141), 424 lignes, pied de page inchangé.
- PDF : régénéré avec le script habituel du projet (moteur lualatex), pastilles colorées dans une copie temporaire, le `.md` gardant les émojis. 12 pages, phrase présente, pastilles vertes et orange vues page 4. Pastilles : 93 avant, 94 après (la 🟡 ajoutée).
- Wiki : même remplacement, 424 lignes.
- Scan de secrets (motif *sk-ant-*) : vide sur les trois copies.

### A4. Commits et pushs (après « go commit » puis « go push »)

| Dépôt | Commit | Contenu |
|---|---|---|
| `Riemann_Lab_IA` | afbed8a | PDF du guide seul |
| Wiki, branche master | d1cdc4c | page du guide seule |

Aucun `--force`. Les `.md` locaux sont restés hors commit.

### A5. État après

- Wiki en ligne : HTTP 200, nouvelle phrase avec 🟢 vue dans Chrome.
- PDF publié (relu depuis GitHub) : 12 pages, nouvelle phrase présente.
- `.md` local : 424 lignes.

### A6. Non établi

L'ouverture automatique de Chrome par l'alias n'a pas été vérifiée par Claude Code : l'alias n'a pas été lancé, conformément au prompt. Le guide la garde en 🟡.

### A7. Reste à faire

- hprzeta donne `HANDOFF_TOOLS_20261129.md` (dossier `A_DEPOSER/`) à claude.ai, projet TOOLS ZETA.
- Points hors périmètre non traités : R4, R10, R11, R14 à R19.

## Partie B. Tunnel WireGuard distant (O12) et document secret du cluster

### B1. Demande et conduite de la session

Départ : analyser les fichiers de diagnostic téléchargés, dire où est le problème WireGuard et proposer un correctif. Instructions de hprzeta, en bloc de citation :

> on garde comme sa .passons a la corection du probleme li les md telecharger de diagnostic dans telechargement et anlyse et dit ou est le pb wirguard et propse soltion de correction

> sa va trop vite alons ligne par ligne reprenon etape 5.je suis en 4 g et wirgard sur tel est ative

> go modifier la règle

> go clôture . 2 je garde ces ancien sa me permet de voir historique .3 oui je veux un check liste de prevention. [...] je voudrai [...] un doc avec les 5 pc avec : name - ipv4 - ipv6, ssh key, box pareil [...] un pdf avec shema reel [...] tu fera un encadre acote avec les point de cekliste sensible

Claude Code a travaillé en lecture seule sur PC1, puis guidé hprzeta ligne par ligne sur PC4, le téléphone et la box (règle S5 : aucune commande à distance sur PC4 ni sur la box).

### B2. Diagnostic : chaîne de preuves (toutes mesurées)

| Étape | Constat |
|---|---|
| PC1 en partage 4G | aucun handshake, 0 octet reçu, ping du bastion perdu à 100 % |
| Téléphone en 4G | aucun handshake non plus |
| PC4 (sur place) | allumé depuis 13 jours, interface `wg0` montée avec ses 2 pairs |
| Pare-feu de PC4 | règle pf qui laisse passer l'UDP 51820 |
| DuckDNS | l'adresse AAAA publiée est celle de PC4 (aucun enregistrement A) |
| Écoute sur PC4 | `tcpdump` sur `re0` vide pendant un essai en 4G : les paquets n'arrivent pas |
| Box SFR | règle IPv6 active, mais sa destination n'est plus l'adresse de PC4 |

Cause : **SFR a changé le préfixe IPv6 délégué** du foyer. Les règles IPv6 manuelles de la box visaient l'ancien préfixe. L'hypothèse du 21/11 (« `wg0` non remonté sur PC4 ») était fausse : PC4 n'avait jamais été éteint.

### B3. Correctif et test final

- Dans la box, le formulaire « Editer » ne permet pas de changer la destination d'une règle (constat de la session, contraire à ce que Claude Code avait annoncé). hprzeta a donc créé une nouvelle règle vers l'adresse courante de PC4 (choisie dans la liste des appareils actifs) ; les deux anciennes règles restent désactivées, par choix de hprzeta pour garder l'historique.
- `tcpdump` sur PC4 : un paquet WireGuard venant de la 4G arrive à la bonne adresse. Téléphone : 372 octets reçus (avant : 0).
- PC1 en partage 4G : handshake à 16 secondes, 25 Kio reçus, ping du bastion sans perte (environ 70 ms) ; `zeta-cluster` fonctionne sur les 5 PC (rapporté par hprzeta).

### B4. Fichiers produits (tous privés, hors dépôt)

- **Fiche de diagnostic** du 29/11 : section « Résultat » et checklist de prévention en 7 points ; ligne de l'INDEX passée à « résolu » ; copie sans IP publiée dans `docs/diagnostics/`.
- **Dossier `~/zeta_inventaire/SECRET_LOCAL/`** (droits 700) : document réel du cluster en `.md` (source), `.csv` (pour l'outil local) et PDF A3 (schéma réel PC1 à PC5, box, PC4, DuckDNS, téléphone, Proton Drive, flux, encadré de 11 points sensibles, tableaux), animation HTML à 4 modes (maison, extérieur en 4G, panne du 29/11, sauvegardes de nuit et campagne PC1-PC2), deux générateurs et un relevé de configuration de PC1 sans clé privée.
- Valeurs relevées en direct : adresses des PC2, PC3, PC4, PC5, AAAA DuckDNS, 3 règles de la box, clés publiques WireGuard (PC4 changée à la rotation du 15/11, PC1 inchangée, téléphone), empreintes SSH.
- Flux de sauvegarde relevés : `rsync` PC1 vers PC3 à 01h50, `rclone` PC3 vers Proton Drive à 02h00 (carte du 26/09, non revérifiée), copie du hors-git PC1 vers Proton Drive à 02h30, publication des diagnostics vers Proton, campagne PC1-PC2 à la demande.

### B5. Autres changements de la session

- Script `wg_auto.sh` : anti-boucle de relance, commité et poussé (2bcab09) avant la séance sur place ; **non testé sur le vrai réseau**.
- Alias `vpn-on` (lance `wg_auto.sh`) et `vpn-off` (coupe `wg0`) ajoutés au `.bashrc`, non testés en conditions réelles.
- Profil WireGuard du téléphone : le réseau local de la maison retiré du champ « Adresses » par hprzeta ; non encore retesté en 4G.
- Script de sauvegarde `zeta_backup_horsgit.sh` : le jeu 6 (archive chiffrée gpg) inclut maintenant le dossier secret ; **envoi réel non fait** (demande une phrase de passe).
- Commits locaux, sans push : dépôt de code `d6d6eb0` (tableau de bord local et script de sauvegarde), wiki `f5f1192` (O12 résolu dans STACK).
- Suivi mis à jour : Handoff local, mémoire du projet, STACK du wiki.

### B6. Risques notés et non établi

- Le dossier secret n'était sauvegardé nulle part : corrigé dans le script, mais l'envoi chiffré reste à faire.
- Non établi : cron `rclone` de 02h00 sur PC3 (utilisateur différent), destination de `zeta_monitor.sh`, caractère « temporary » de l'adresse de PC4, cause de l'échec de `wg-quick@wg0` au démarrage de PC1.

### B7. À faire demain (30/11)

1. Lancer `zeta-backup-horsgit`, jeu 6, phrase de passe deux fois, puis vérifier la présence de l'archive sur Proton ; corriger ensuite le point sensible 9 du PDF et de l'animation.
2. Retester le tunnel du téléphone en 4G après la correction du champ « Adresses ».
3. Tester `vpn-on`, `vpn-off` et `wg_auto.sh` à la prochaine bascule maison et déplacement.
4. Restes WireGuard : `wg-quick@wg0` au démarrage, rotation de la clé privée de PC1, adresse de PC4 « temporary ».
5. Confirmer le cron `rclone` de PC3 et la destination de `zeta_monitor.sh`.
6. Décisions : intégrer le CSV secret au tableau de bord, cherry-pick de `wg_auto.sh` vers les autres branches, push des commits locaux.

---
*Mis à jour le 2026-11-29 — 129 lignes*
