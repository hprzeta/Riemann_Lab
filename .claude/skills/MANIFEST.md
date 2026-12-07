# MANIFEST des skills — Riemann_Lab

> Référence = dépôt `.claude/skills/` (D9). Copie = compte claude.ai. Aucune copie dans les projets claude.ai.
> **Hash** = SHA-256 du **corps** de `SKILL.md` (sans frontmatter, espaces de fin de ligne et lignes vides finales retirés) : le compte ne conserve que `name` et `description`, un hash du fichier entier divergerait à tort.
> **Colonne compte** : à remplir **à la main** avec le hash fourni par claude.ai après l'ajout ; le script ne peut pas lire le compte. **Relevé du 01/12/2026** : hash du corps lu dans la copie synchronisée du compte (`~/.claude/skills/synced/`, synchronisée le jour même) ; « — » = skill absent du compte. **Relevé du 07/12/2026 (soir)** : 19 skills dans le compte (18 `riemann-*` + `grilling`), identiques à `Riemann_Lab_IA` `2e45777` (name, description, corps) ; comparaison faite par claude.ai, rapportée par hprzeta. `grill-me` : retiré du compte, gardé dans le dépôt (D19/D23).
> **Règle de mise à jour** : modifier d'abord dans le dépôt, puis repasser dans le compte, puis mettre à jour ce manifeste. Jamais l'inverse sans le dire.
> Contrôle : `scripts/skills_manifest_check.sh` (lecture seule, sans réseau, code non nul si dérive).

## Skills du dépôt

| nom | version | hash du corps | dépôt | compte | date |
|---|---|---|---|---|---|
| grill-me | — | 6fdf7bfbe182b2985e41328028aa565b457a160d1e7ae7853c7ad0d101bb5bdc | ✅ | — | 2026-12-07 |
| grilling | — | 523ab62b7f2241838c2f4168505cc77e498759f0897e42eac25fc2a4a6783bc6 | ✅ | 523ab62b7f2241838c2f4168505cc77e498759f0897e42eac25fc2a4a6783bc6 | 2026-11-28 |
| riemann-agent-bridge | — | a5605585e8817aab3b871c126b5dc5f2564e9bbaaf79bdb605b5605e0644c1fb | ✅ | a5605585e8817aab3b871c126b5dc5f2564e9bbaaf79bdb605b5605e0644c1fb | 2026-11-28 |
| riemann-bastion-hardening | — | 9a074161563ef7544a136a9cb269a4fa8fbadc2fce264e4f79b9d72ca6f33f4a | ✅ | 9a074161563ef7544a136a9cb269a4fa8fbadc2fce264e4f79b9d72ca6f33f4a | 2026-11-28 |
| riemann-code-review | — | 0555e8b90f76710bb4ab18af976f08fa67a20644ed7307eaa7cfcc6105d32281 | ✅ | 0555e8b90f76710bb4ab18af976f08fa67a20644ed7307eaa7cfcc6105d32281 | 2026-11-28 |
| riemann-explicit-formula | 1.0 | 71c1c56a9299ed2f14112118d8cd6b86a6f78c984d99796fd4f8a9d940e0eca4 | ✅ | 71c1c56a9299ed2f14112118d8cd6b86a6f78c984d99796fd4f8a9d940e0eca4 | 2026-12-07 |
| riemann-lab | — | ce77ab219ff932df1e3e5fb64d37dd7dcae2c8b2f4bf0d4e7812559afc91abe4 | ✅ | ce77ab219ff932df1e3e5fb64d37dd7dcae2c8b2f4bf0d4e7812559afc91abe4 | 2026-11-28 |
| riemann-literature-scout | — | e80ef68e71b84187fefbed46ce0f45dc9a5a3cc3fb335036dd49ff49e1a75fb8 | ✅ | e80ef68e71b84187fefbed46ce0f45dc9a5a3cc3fb335036dd49ff49e1a75fb8 | 2026-11-28 |
| riemann-phase-c-illinois | — | 8f7301df17764497d16533153f8ca234834d160015b95aa0aec8955addb6315b | ✅ | 8f7301df17764497d16533153f8ca234834d160015b95aa0aec8955addb6315b | 2026-11-28 |
| riemann-proof-status | — | 4b2d7d2fee32a5d980df1fe21d12c928bdbda1626f5553e353f5e99cf7568fae | ✅ | 4b2d7d2fee32a5d980df1fe21d12c928bdbda1626f5553e353f5e99cf7568fae | 2026-11-28 |
| riemann-security-review | — | 647c886ded0274685da271c5a56f84115d89a196616d35e6ef37a2f4c66631bd | ✅ | 647c886ded0274685da271c5a56f84115d89a196616d35e6ef37a2f4c66631bd | 2026-11-28 |
| riemann-site-check | — | 93bca3dae44989d5e0fa513ab408343fe42707cc77b7c6d824e5ca735c15a477 | ✅ | 93bca3dae44989d5e0fa513ab408343fe42707cc77b7c6d824e5ca735c15a477 | 2026-12-07 |
| riemann-site-update | — | 1e7aaf1ab46836c25d64ca3e2428accff8ccd6dbf1bebcf967deeafc7743f84e | ✅ | 1e7aaf1ab46836c25d64ca3e2428accff8ccd6dbf1bebcf967deeafc7743f84e | 2026-11-28 |
| riemann-skill-install-audit | 1.1 | b25dd3d1df0588954985aa135bfd00c949c4d65b876d4091f9844beaf9918c52 | ✅ | b25dd3d1df0588954985aa135bfd00c949c4d65b876d4091f9844beaf9918c52 | 2026-12-07 |
| riemann-statistics-gue | — | 0057849a58a371afa81336aa48f4f6245992780f0a17ef83e58450b7fb17c82d | ✅ | 0057849a58a371afa81336aa48f4f6245992780f0a17ef83e58450b7fb17c82d | 2026-11-28 |
| riemann-token-hygiene | 1.1 | 2ef9c86bd753018917c77c5ece2f7c23e3d03333bfd0ce0e516f272386049365 | ✅ | 2ef9c86bd753018917c77c5ece2f7c23e3d03333bfd0ce0e516f272386049365 | 2026-12-07 |
| riemann-video-digest | 1.0 | 01dff7c9111aaa2f2d78ff61808aedf065c065057d411a9739bbd576006eb0d2 | ✅ | 01dff7c9111aaa2f2d78ff61808aedf065c065057d411a9739bbd576006eb0d2 | 2026-12-07 |
| riemann-viz | 1.0 | 270189361aee76b425700565fec875545b23aa4152a48c9c1d5ec3220e42b3e1 | ✅ | 270189361aee76b425700565fec875545b23aa4152a48c9c1d5ec3220e42b3e1 | 2026-12-07 |
| riemann-wireguard-diagnostic | — | 4f6df18bc05fd4b9532d7d45801402269a3f8200af4ecdc8d23cb83d7efe3ad5 | ✅ | 4f6df18bc05fd4b9532d7d45801402269a3f8200af4ecdc8d23cb83d7efe3ad5 | 2026-11-28 |
| riemann-zeta-diagnostic | — | 38e466f97144d450759205bbb659f2e3d0af5a490e90d1c1354550380edec109 | ✅ | 38e466f97144d450759205bbb659f2e3d0af5a490e90d1c1354550380edec109 | 2026-11-28 |

## Plugin superpowers (mode a : plugin présent, rien copié)

Source : github.com/obra/superpowers · version 7.0.2 · licence MIT · aucun commit épinglable (pas de `.git`, voir audit du 28/11/2026).
`using-superpowers` : exclu dans ce projet (règle ajoutée à `CLAUDE.md`).

| nom | version | hash du corps | dépôt | compte | date |
|---|---|---|---|---|---|
| systematic-debugging | 7.0.2 | f0fb3e1cb923ab829c8470bba3bcbc57f455e5de5f9560fd4c3a01fd71f3e4c0 | plugin | à renseigner | 2026-11-28 |
| test-driven-development | 7.0.2 | abd0c31f9c73bf9695e2b96c08aa8917a9eded28328076390da85651a673e585 | plugin | à renseigner | 2026-11-28 |
| verification-before-completion | 7.0.2 | 5c9485086d34a5256ea0b5ea5db52a5e193da994b86d0186aa8160b7843717cc | plugin | à renseigner | 2026-11-28 |
| writing-skills | 7.0.2 | 430ea944cd67cece9c12abbbeb6532d22c89fb24c427fbceb1c85f34798cbc45 | plugin | à renseigner | 2026-11-28 |

---
Mis à jour le 2026-12-07 · 47 lignes
