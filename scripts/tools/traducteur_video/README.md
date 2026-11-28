# traducteur_video

Application web locale de traduction et de fiches de cours à partir de vidéos YouTube (hors calcul des zéros de ζ).
Serveur Flask sur `127.0.0.1:5000`, lancé par l'alias `zeta-traducteur` (il ouvre le navigateur).

## Modules

| Fichier | Rôle |
|---|---|
| `app.py` | Serveur et page : traduction, transcription gratuite, fiche (payante), jauge, MP3, marque-page « Envoyer à Zeta » |
| `traduire_video.py` | Sous-titres anglais (manuels puis automatiques), traduction par lots de 60, écriture du texte source `.md` |
| `fiche.py` | Fiche de cours : UN appel API par vidéo, plan imposé, frontmatter et pied de page écrits par le code |
| `fiche_pdf.py` | Fiche `.md` en PDF (ReportLab) ; exécuté par le venv du projet `zeta_env`. Les formules restent en LaTeX brut |
| `jauge.py` + `jauge_tarifs.json` | Jauge de dépense (estimation locale), tarifs, budget, confirmation à 100 % |
| `noms.py` | Nom de base commun `AAAAMMJJ_<idvidéo>[_<titre-court>]` : texte, fiche, PDF et MP3 se retrouvent par l'id |
| `audio_mp3.py` | Voix française Piper et encodage MP3, en local |
| `test_*.py` | Tests avec faux client API : aucun appel réel, aucune clé |

## Règles

- **La clé API n'est jamais dans ce dossier.** Elle vit dans `~/.config/zeta-secrets/anthropic.env` (droits 600, créée par `zeta-cle-installer`).
- Les tarifs de `jauge_tarifs.json` sont **non vérifiés** (relevés le 28/11/2026) ; la jauge est une estimation, la facture réelle est dans la Console.
- Le cumul de la jauge est hors dépôt : `~/.local/share/zeta-traducteur/jauge.json`.
- Sorties locales : `md/tools/` (texte source, fiches) et `pdf/tools/fiches/` ; jamais `/mnt/vault_rag`.
- Copie du code en service : `~/traducteur_video/` (à recopier depuis ce dossier après chaque modification).

## Tests

`env -u ANTHROPIC_API_KEY ~/traducteur_video/venv/bin/python test_fiche.py` (idem `test_jauge.py`, `test_noms.py`,
`test_transcription.py`, `test_limite_segments.py`). Les fiches PDF exigent `~/projet_zeta/zeta_env` (ReportLab).

---
*Mis à jour le 2026-11-29 — 33 lignes*
