# traducteur_video

Application web locale de traduction de vidéos EN→FR (hors calcul des zéros de ζ).

## Les 3 fichiers

| Fichier | Rôle |
|---|---|
| `app.py` | Serveur Flask local (`127.0.0.1:5000`) : interface et API (`/api/lancer`, `/api/mp3`, `/api/etat`) |
| `traduire_video.py` | Transcription et traduction de la vidéo (appel au SDK `anthropic`) |
| `audio_mp3.py` | Génération de la voix (Piper) et encodage MP3 |

## Lancement

Par l'alias : `zeta-traducteur` (installé par `scripts/tools/installer_alias_tools_zeta.sh`).
Attendre `Running on http://127.0.0.1:5000`.

## Dépendances

`requirements.txt` : paquets du venv (`~/traducteur_video/venv`).

## Sécurité

**La clé API n'est jamais dans ce dossier.** Elle est demandée au lancement (saisie masquée),
passée par variable d'environnement, jamais écrite dans un fichier.
Le serveur écoute en local uniquement.

---
*Mis à jour le 2026-11-28 — 29 lignes*
