# Test automatique de mise à jour du site — 08/12/2026
> Lecture seule, sans Chrome. Commits examinés : 16 (dépôt, dont 9 reports sur les branches miroirs) · 3 (wiki).

Aucun fichier de `docs/` ni `README.md` ne figure dans les commits fournis. Ceux-ci touchent les skills, `CLAUDE.md`, TELANDROID, `zeta-scan-tel` et le suivi (`Handoff.md`, `JOURNAL.md`). Les 🟡 à corriger sont des textes de suivi ou d'inventaire, pas le site.

## 1. Tableau de validation

| Élément | Statut | Preuve | Reste à corriger |
|---|---|---|---|
| Site en ligne et `docs/index.html` | 🟢 | WebFetch (par sous-agent) comparé par Grep au fichier local : bandeau (10 016 474 zéros, 138 069, V17), 12 animations, 1258 passages, pied « mis à jour le 12/11/2026 » | Rien |
| Frise V1 → V17 | 🟢 | Lue en ligne : elle va jusqu'à V17 ; aucune version nouvelle dans les commits examinés | Rien |
| Valeurs du site à propager | 🟢 | `git log` fourni : aucune nouvelle valeur de zéros, de performance, d'animations ou de RAG | Rien |
| Anciens noms des 3 skills renommés | 🟢 | Grep : les occurrences lues sont historiques (journal, archives, audits) ou signalent le renommage | Rien |
| Tableau « Skills Claude » de `STACK.md` | 🟡 | Lecture des lignes 301 à 319, comparée à `MANIFEST.md` : 15 skills listés sur 20 | Ajouter 5 lignes |
| Nombre de skills dans `Structure-Projet-Complet.md` | 🟡 | Ligne 121 : « 5 skills actifs » ; `MANIFEST.md` en liste 20 | Corriger la ligne |
| `Handoff.md`, section « REPRENDRE ICI » du 07/12 | 🟢 | Lecture : TELANDROID et `zeta-scan-tel`, en-tête au 07/12 | Rien |
| `JOURNAL.md`, entrée la plus récente | 🟢 | Lecture : 07/12, renommage des skills | Rien |
| `MANIFEST.md` | 🟢 | Lecture : 18 `riemann-*` et `grilling`, `grill-me`, cohérent avec sa note. Les hashs ne sont pas recalculés | Rien |
| Liens | 🟢 | Contrôle du script : 39 sur 39 | Rien |
| Nombre de lignes | 🟡 | Contrôle du script : 5 🟢, 1 🟡, 7 sans pied chiffré. `CLAUDE.md` annonce 329 pour 330 | Recaler le pied |
| Secrets (34 signalements) | 🟢 | Lecture et recherche ciblée : noms de motifs, mots comme `PasswordAuthentication` ou `NOPASSWD`, nom d'unité systemd pris pour un e-mail, adresses déjà masquées. Aucun jeton, clé privée ou sous-domaine DDNS réel trouvé dans le wiki | Rien ; les 34 lignes n'ont pas toutes été relues une à une |
| Nom de réseau mobile en clair dans le wiki (hors liste du script) | 🟡 | Grep : `Diagnostic-WireGuard-Hotspot.md:127`, `JOURNAL.md:1073`, `JOURNAL.md:1090`. Antérieur aux commits examinés | Masquage à décider par hprzeta |
| Formules, contrôle statique | 🟢 | Contrôle du script : 0 motif à risque | Rien |
| Formules, rendu réel | 🟡 | Non vérifié (pas de Chrome) | Voir section 3 |

## 2. Corrections proposées

| page | ligne in | ligne out | date heure |
|---|---|---|---|
| `CLAUDE.md:330` | `*CLAUDE.md - racine - source Riemann_Lab_C (sync 4 branches) - hprzeta - Mis à jour le 2026-12-07 — 330 lignes*` | `*CLAUDE.md - racine - source Riemann_Lab_C (sync 4 branches) - hprzeta - Mis à jour le 2026-11-22 — 329 lignes*` | À FAIRE |
| `STACK.md`, après la ligne 319 | Ligne ajoutée : skill `riemann-explicit-formula`, ✅, « Test numérique de la formule explicite avec les zéros calculés » | (absente) | À FAIRE |
| `STACK.md`, idem | Ligne ajoutée : skill `riemann-viz`, ✅, « Graphiques de Z(t), des zéros et de leurs écarts » | (absente) | À FAIRE |
| `STACK.md`, idem | Ligne ajoutée : skill `riemann-skill-install-audit`, ✅, « Audit en lecture seule avant installation d'un skill, plugin ou MCP tiers » | (absente) | À FAIRE |
| `STACK.md`, idem | Ligne ajoutée : skill `riemann-token-hygiene`, ✅, « Réduction des tokens, réponses et code courts » | (absente) | À FAIRE |
| `STACK.md`, idem | Ligne ajoutée : skill `riemann-video-digest`, ✅, « Fiche d'idée à partir d'une vidéo ou de captures » | (absente) | À FAIRE |
| `Structure-Projet-Complet.md:121` | `│   └── skills/                          # Skills versionnés (20 skills : 18 riemann-*, grilling, grill-me)` | `│   └── skills/                          # Skills versionnés (5 skills actifs)` | À FAIRE |
| `Diagnostic-WireGuard-Hotspot.md:127` | `([SSID]). Objectif : valider la bascule automatique maison/déplacement de` | `([nom du réseau en clair]). Objectif : valider la bascule automatique maison/déplacement de` | À FAIRE, si hprzeta le décide |
| `JOURNAL.md:1073` et `:1090` | `[SSID]` à la place du nom | nom du réseau en clair | À FAIRE, si hprzeta le décide |

Notes d'application :
- **`CLAUDE.md` :** la date proposée s'appuie sur le report de la ligne `using-superpowers` (`a5b285d`, `16af963`, `98d9e40`, 07/12). Le commit d'origine sur `Riemann_Lab_IA` n'est pas dans le journal fourni. Le pied est à corriger sur les 4 branches.
- **`STACK.md` :** avec 5 lignes de plus, le fichier passe de 747 à 752 lignes. Recaler son pied de page et sa date au moment de la modification.
- **`JOURNAL.md` :** le fichier est en ajout seul, le masquage d'une ancienne entrée demande donc un accord explicite. Il ne retire pas le nom de l'historique Git.

## 3. Non vérifié ici (à faire avec Chrome)
- Rendu des formules du site et du wiki (`.katex-error`, formules brutes).
- Erreurs de console JavaScript et fonctionnement des 12 animations.
- Affichage mobile à 390 px.
- Pages du wiki en ligne : seuls les fichiers locaux ont été lus.
- Contenu du PDF `Guide_Scripts_Cluster_Zeta_20261207_public.pdf`, ajouté par `a29c3bb` : ni son texte ni l'absence d'identifiants n'ont été contrôlés ici.
- Hashs du manifeste et copie des skills du compte claude.ai (`skills_manifest_check.sh` non exécuté).

---
*RAPPORT_TEST_AUTO_MAJ_SITE_20261208_0720.md · test automatique (lecture seule) · 08/12/2026 07:23 · 54 lignes*
