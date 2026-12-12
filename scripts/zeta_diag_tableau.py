#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
zeta_diag_tableau.py — Tableau de bord de diagnostic du cluster Zêta (LECTURE SEULE).

Usage :
    python3 scripts/zeta_diag_tableau.py                  # sert sur http://127.0.0.1:8765
    python3 scripts/zeta_diag_tableau.py --q "wireguard"  # idem, avec une recherche initiale
    python3 scripts/zeta_diag_tableau.py --port 8800 --ouvrir

Principe :
  - une zone de recherche (« analyse souci de Wirgard ») ; les fautes de frappe sont tolérées
    et un mot-clé est élargi à tout son champ (wireguard -> wg0, handshake, endpoint, DuckDNS...) ;
  - le script parcourt wiki, Handoff, JOURNAL, STACK, diagnostics, mémoire, prompts, scripts ;
  - chaque passage trouvé reçoit une sévérité : rouge (actif / non résolu), jaune (incertain /
    mixte), vert (résolu), gris (information) ;
  - cliquer une ligne ouvre le fichier complet avec les passages surlignés, un badge de compteur
    d'occurrences et des boutons précédent / suivant.

Sécurité :
  - n'écoute QUE sur 127.0.0.1 ; contrôle de l'en-tête Host (anti DNS-rebinding) ;
  - n'écrit rien, ne modifie rien, aucun réseau sortant ;
  - toute valeur sensible (IP, MAC, clé, token, e-mail, sous-domaine DDNS) est masquée avant
    d'être servie, conformément aux règles du projet.
"""
import argparse                                    # lecture des options de la ligne de commande
import difflib                                     # tolérance aux fautes de frappe (Wirgard -> WireGuard)
import hashlib                                     # identifiants courts et stables des fichiers
import html                                        # échappement HTML (anti-injection)
import json                                        # réponses de l'API
import os                                          # parcours des dossiers
import re                                          # expressions régulières
import sys                                         # messages d'erreur
import webbrowser                                  # ouverture facultative du navigateur
from datetime import datetime                      # date de modification des fichiers
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer   # serveur local
from pathlib import Path                           # chemins
from urllib.parse import parse_qs, urlparse        # lecture des paramètres d'URL

# ───────────────────────── 1. SOURCES PARCOURUES ─────────────────────────
HOME = Path.home()                                 # dossier personnel
PROJ = HOME / "projet_zeta"                        # racine du dépôt
SOURCES = [                                        # (racine, libellé ; None = sous-dossier)
    (PROJ / "Riemann_Lab.wiki", "Wiki"),                               # wiki : Handoff, JOURNAL, STACK...
    (HOME / "riemann_handoff", "Handoff local"),                       # Handoff local hors dépôt
    (HOME / "zeta_inventaire" / "DIAGNOSTIC", "Diagnostics privés"),   # diagnostics du cluster
    (HOME / ".claude" / "projects" / "-home-riemann-projet-zeta" / "memory", "Mémoire Claude"),
    (PROJ / "src" / "ia" / "prompts", None),                           # HR_ZETA, RESAU_ZETA, SITE_ZETA...
    (PROJ / "scripts", "Scripts"),                                     # wg_auto.sh, etc.
    (PROJ / "pdf", "Rapports"),                                        # pdf/securite, pdf/site
    (PROJ / ".claude", "Skills et règles"),                            # skills riemann-*
    (PROJ / "docs", "Docs publiés"),                                   # inclut docs/archive (discussions)
    (PROJ / "md", "Guides locaux"),                                    # inclut md/archive
    (PROJ / "CLAUDE.md", "Contexte projet"),                           # règles du projet
]
EXTENSIONS = {".md", ".sh", ".py", ".txt"}         # types de fichiers lus
DOSSIERS_EXCLUS = {".git", "zeta_env", "node_modules", "secrets_local", "__pycache__", "images"}
TAILLE_MAX = 4 * 1024 * 1024                       # on ignore les fichiers de plus de 4 Mo
MAX_PASSAGES = 600                                 # plafond de passages renvoyés par recherche

# ───────────────────────── 2. MASQUAGE DES VALEURS SENSIBLES ─────────────────────────
def _ipv6(m):                                      # évite de masquer un simple « :: » de code
    return m.group(0) if len(m.group(0)) < 4 else "[IPv6]"

MASQUES = [                                        # (motif, remplacement) appliqués dans cet ordre
    (re.compile(r"(?i)\b[\w-]+\.duckdns\.org"), "[DDNS].duckdns.org"),            # sous-domaine DDNS
    (re.compile(r"\b(?:ghp_|github_pat_|sk-ant-|sk-)[A-Za-z0-9_\-]{10,}"), "***"),  # jetons connus
    (re.compile(r"\b[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}\b"), "***"),  # UUID (token DuckDNS)
    (re.compile(r"\b[A-Za-z0-9+/]{43}="), "[CLÉ]"),                                # clé WireGuard (base64)
    (re.compile(r"(?i)\b(token|passw\w*|api[_ -]?key|psk|secret)(\s*[=:]\s*)\S+"),
     lambda m: m.group(1) + m.group(2) + "***"),                                   # valeur après « token= »
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[E-MAIL]"),                         # adresse e-mail
    (re.compile(r"\b(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}\b"), "[MAC]"),            # adresse MAC
    (re.compile(r"(?i)(?<![\w:])(?:[0-9a-f]{1,4}:){7}[0-9a-f]{1,4}(?![\w:])"), "[IPv6]"),   # IPv6 complète
    (re.compile(r"(?i)(?<![\w:])(?:[0-9a-f]{1,4}:){0,6}[0-9a-f]{0,4}::(?:[0-9a-f]{1,4}:){0,6}[0-9a-f]{0,4}(?![\w:])"), _ipv6),
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "[IP]"),                          # IPv4
]

def masquer(texte):                                # applique tous les masques à un texte
    for motif, remplacement in MASQUES:
        texte = motif.sub(remplacement, texte)
    return texte

# ───────────────────────── 3. EXPANSION DE LA RECHERCHE ─────────────────────────
STOPWORDS = {"analyse", "analyser", "souci", "soucis", "probleme", "problème", "problemes", "problèmes",
             "de", "du", "des", "d", "l", "le", "la", "les", "un", "une", "sur", "et", "en", "au", "aux",
             "a", "à", "pour", "mon", "ma", "mes", "ce", "cette", "avec", "dans", "sujet", "tableau"}

GROUPES = {                                        # alias reconnus -> termes réellement cherchés (regex)
    "wireguard": (["wireguard", "wg", "wg0", "tunnel", "tunnels", "vpn", "handshake", "endpoint",
                   "allowedips"],
                  [r"wireguard", r"\bwg0\b", r"wg-quick", r"wg_auto", r"handshake", r"allowed-?ips",
                   r"endpoint", r"zeta-vpn", r"\b51820\b", r"wgaip", r"tunnel"]),
    "duckdns": (["duckdns", "ddns", "duck", "dyndns"],
                [r"duckdns", r"duck\.sh", r"ddns", r"\bAAAA\b"]),
    "ipv6": (["ipv6", "slaac", "cgnat"], [r"ipv6", r"slaac", r"cgnat"]),
    "proton": (["proton", "protonvpn"], [r"proton ?vpn", r"\bproton\b"]),
    "box": (["box", "sfr", "pare-feu"], [r"\bbox\b", r"\bsfr\b", r"pare-feu"]),
}

def expanser(requete):                             # requête libre -> (termes affichés, motif compilé)
    mots = re.findall(r"[\wÀ-ÿ.-]+", requete.lower())          # découpe en mots
    mots = [m for m in mots if m not in STOPWORDS and len(m) >= 2]   # retire les mots creux
    termes, libelles = [], []
    for mot in mots:                               # un mot peut appartenir à un groupe (faute tolérée)
        trouve = None
        for nom, (alias, _) in GROUPES.items():
            if mot in alias or difflib.get_close_matches(mot, alias, n=1, cutoff=0.75):
                trouve = nom
                break
        if trouve:                                 # on ajoute tout le champ du groupe
            if trouve not in libelles:
                libelles.append(trouve)
                termes += GROUPES[trouve][1]
        elif len(mot) >= 3:                        # sinon mot littéral
            libelles.append(mot)
            termes.append(re.escape(mot))
    if not termes:
        return [], None
    return libelles, re.compile("(?:" + "|".join(termes) + ")", re.I)

# ───────────────────────── 4. SÉVÉRITÉ ─────────────────────────
ROUGE = re.compile(r"🔴|\bKO\b|en panne|\bpanne\b|injoignable|aucun handshake|sans handshake|"
                   r"\brx ?[=:]? ?0\b|[ée]chec|\bmort\b|bloqu|p[ée]rim|cass[ée]|ne monte pas|"
                   r"non r[ée]solu|refus|\berreur|timeout|impossible", re.I)
JAUNE = re.compile(r"⚠|⚪|🟡|hypoth|non prouv|[àa] v[ée]rifier|non [ée]lucid|probable|pi[èe]ge|"
                   r"attention|risque|[àa] surveiller|inexpliqu|[àa] tester|rapport[ée]|non revérifi|"
                   r"non rev[ée]rifi|fausse piste|ambigu", re.I)
VERT = re.compile(r"✅|🟢|r[ée]solu|corrig[ée]|valid[ée]|fonctionnel|op[ée]rationnel|r[ée]ussi|"
                  r"r[ée]tabli|confirm[ée]|le tunnel monte|handshake (?:ok|r[ée]ussi)|\bfix\b", re.I)
VERT_MAJ = re.compile(r"\bOK\b")                  # « OK » en capitales seulement (évite « ok » banal)
OUVERT = re.compile(r"🔴|\bouvert\b|non r[ée]solu|toujours en panne|aucun handshake|\bO12\b", re.I)

def classer_passage(r, j, v, ouvert):
    """Sévérité d'un passage à partir des compteurs de mots : 'r', 'j', 'v' ou 'n' (information).
    Règle (modifiable ici) :
      rouge  = signal d'ouverture ou mots d'échec SANS aucune trace de résolution ;
      vert   = trace de résolution SANS échec ni doute ;
      jaune  = doute seul, ou passage mixte (échec ET résolution = incident décrit puis corrigé) ;
      gris   = aucun mot de sévérité."""
    if ouvert and v == 0:
        return "r"
    if r > 0 and v == 0:
        return "r"
    if v > 0 and r == 0 and j == 0:
        return "v"
    if v > 0:
        return "j"
    if j > 0:
        return "j"
    return "n"

# ───────────────────────── 5. DATES, COMMANDES ─────────────────────────
RX_ISO = re.compile(r"(20\d{2})-(\d{2})-(\d{2})")
RX_FR = re.compile(r"\b(\d{1,2})/(\d{1,2})/(20\d{2})\b")
RX_FRC = re.compile(r"(?:\(|\ble\s|\bdu\s|\bau\s)(\d{1,2})/(\d{2})\b(?!/)")   # « le 22/08 » : année 2026
RX_COMPACT = re.compile(r"(?<!\d)(20\d{2})(\d{2})(\d{2})(?!\d)")

def _iso(a, m, j):                                 # valide et formate une date
    try:
        return datetime(int(a), int(m), int(j)).strftime("%Y-%m-%d")
    except ValueError:
        return None

def premiere_date(texte):                          # première date lisible d'un texte (ou None)
    trouvees = []
    for m in RX_ISO.finditer(texte):
        trouvees.append((m.start(), _iso(m.group(1), m.group(2), m.group(3))))
    for m in RX_FR.finditer(texte):
        trouvees.append((m.start(), _iso(m.group(3), m.group(2), m.group(1))))
    for m in RX_FRC.finditer(texte):
        trouvees.append((m.start(), _iso(2026, m.group(2), m.group(1))))
    trouvees = [t for t in trouvees if t[1]]
    return min(trouvees)[1] if trouvees else None

def date_nom(nom):                                 # date contenue dans le nom de fichier
    m = RX_ISO.search(nom) or None
    if m:
        return _iso(m.group(1), m.group(2), m.group(3))
    m = RX_COMPACT.search(nom)
    return _iso(m.group(1), m.group(2), m.group(3)) if m else None

RX_BACKTICK = re.compile(r"`([^`\n]{2,80})`")
RX_SCRIPT = re.compile(r"[\w./~-]+\.(?:sh|py|conf)\b")
DEBUTS_CMD = ("sudo", "doas", "wg", "dig", "ping", "ssh", "systemctl", "pfctl", "sysctl", "ifconfig",
              "tcpdump", "nc ", "host ", "ip ", "ftp", "curl", "git ", "./", "scripts/", "journalctl",
              "nslookup", "rcctl", "syspatch", "cron")

def extraire_commandes(texte):                     # commandes (entre accents graves) et scripts cités
    sortie = []
    for m in RX_BACKTICK.finditer(texte):
        c = m.group(1).strip()
        if c.startswith(DEBUTS_CMD) and c not in sortie:
            sortie.append(c)
    for m in RX_SCRIPT.finditer(texte):
        if m.group(0) not in sortie:
            sortie.append(m.group(0))
    return sortie[:4]

# ───────────────────────── 6. FICHIERS ─────────────────────────
REGISTRE = {}                                      # identifiant court -> (chemin, libellé affiché)
CACHE = {}                                         # chemin -> (mtime, lignes masquées, dates par ligne)

def lister_fichiers():                             # parcourt les sources et remplit le registre
    resultat = []
    for racine, libelle in SOURCES:
        if not racine.exists():
            continue
        if racine.is_file():                       # source = un seul fichier
            candidats = [(racine, racine.parent)]
        else:
            candidats = []
            for dossier, sous, noms in os.walk(racine):
                sous[:] = [d for d in sous if d not in DOSSIERS_EXCLUS and not d.startswith("Pass")]
                for nom in noms:
                    candidats.append((Path(dossier) / nom, racine))
        for chemin, base in candidats:
            n = chemin.name.lower()
            if chemin.suffix.lower() not in EXTENSIONS or ".bak" in n or "secret" in n or n == "zeta_diag_tableau.py" or "A_DEPOSER" in chemin.parts:
                continue                           # on saute les sauvegardes .bak et fichiers « secret »
            try:
                if chemin.stat().st_size > TAILLE_MAX:
                    continue
            except OSError:
                continue
            rel = chemin.relative_to(base).as_posix() if chemin != base else chemin.name
            lib = libelle or rel.split("/")[0]     # prompts : HR_ZETA, RESAU_ZETA...
            if libelle is None and "/" in rel:
                rel = rel.split("/", 1)[1]
            fid = hashlib.sha1(str(chemin).encode()).hexdigest()[:10]
            REGISTRE[fid] = (chemin, f"{lib}/{rel}")
            resultat.append((fid, chemin, lib, rel))
    return resultat

def lire(chemin):                                  # lignes masquées + date courante par ligne (cache)
    try:
        mtime = chemin.stat().st_mtime
    except OSError:
        return [], []
    if chemin in CACHE and CACHE[chemin][0] == mtime:
        return CACHE[chemin][1], CACHE[chemin][2]
    try:
        brut = chemin.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return [], []
    lignes = [masquer(l) for l in brut.splitlines()]
    dates, courante = [], None
    for l in lignes:                               # la date d'un titre « ## 2026-11-15 » vaut jusqu'au suivant
        if l.lstrip().startswith("#"):
            d = premiere_date(l)
            if d:
                courante = d
        dates.append(courante)
    CACHE[chemin] = (mtime, lignes, dates)
    return lignes, dates

def passages_fichier(chemin, rx, lib):             # passages (hits groupés) d'un fichier
    lignes, dates = lire(chemin)
    hits = [i for i, l in enumerate(lignes) if rx.search(l)]
    if not hits:
        return []
    groupes, cur = [], [hits[0]]
    for i in hits[1:]:                             # fusionne les hits distants de 3 lignes au plus
        if i - cur[-1] <= 3:
            cur.append(i)
        else:
            groupes.append(cur)
            cur = [i]
    groupes.append(cur)
    nom_date = date_nom(chemin.name)
    mtime = datetime.fromtimestamp(chemin.stat().st_mtime).strftime("%Y-%m-%d") + "~"
    sortie = []
    for g in groupes:
        s, e = g[0], g[-1]
        fenetre = lignes[max(0, s - 2): min(len(lignes), e + 3)]   # contexte ±2 lignes
        texte = "\n".join(fenetre)
        r = len(ROUGE.findall(texte))
        j = len(JAUNE.findall(texte))
        v = len(VERT.findall(texte)) + len(VERT_MAJ.findall(texte))
        sortie.append({
            "s": s, "e": e,
            "occ": sum(len(rx.findall(lignes[i])) for i in g),
            "sev": classer_passage(r, j, v, bool(OUVERT.search(texte))),
            "date": dates[s] or nom_date or premiere_date(texte) or mtime,
            "cmds": extraire_commandes(texte),
            "extrait": lignes[max(0, s - 1): min(len(lignes), e + 2)][:6],
        })
    return sortie

def surligner(ligne, rx, sev):                     # échappe une ligne et entoure les hits d'un <mark>
    sortie, pos = [], 0
    for m in rx.finditer(ligne):
        sortie.append(html.escape(ligne[pos:m.start()]))
        sortie.append(f'<mark class="{sev}">{html.escape(m.group(0))}</mark>')
        pos = m.end()
    sortie.append(html.escape(ligne[pos:]))
    return "".join(sortie)

def rechercher(requete):                           # recherche complète -> dictionnaire JSON
    libelles, rx = expanser(requete)
    if rx is None:
        return {"termes": [], "passages": [], "compte": {}, "fichiers": 0, "tronque": False}
    passages, fichiers = [], 0
    for fid, chemin, lib, rel in lister_fichiers():
        ps = passages_fichier(chemin, rx, lib)
        if not ps:
            continue
        fichiers += 1
        for p in ps:
            extrait = " ⏎ ".join(surligner(l.strip()[:220], rx, p["sev"]) for l in p["extrait"])
            passages.append({"fid": fid, "ligne": p["s"] + 1, "fichier": f"{lib}/{rel}", "projet": lib,
                             "date": p["date"], "sev": p["sev"], "occ": p["occ"],
                             "extrait": extrait[:900], "cmds": p["cmds"]})
    compte = {k: sum(1 for p in passages if p["sev"] == k) for k in "rjvn"}
    compte["occ"] = sum(p["occ"] for p in passages)
    passages.sort(key=lambda p: p["date"].rstrip("~"), reverse=True)     # récent -> ancien
    passages.sort(key=lambda p: p["date"].endswith("~"))                 # dates approximées (~) en dernier (tri stable)
    tronque = len(passages) > MAX_PASSAGES
    return {"termes": libelles, "passages": passages[:MAX_PASSAGES], "compte": compte,
            "fichiers": fichiers, "tronque": tronque, "total": len(passages)}

# ───────────────────────── 7. CHRONOLOGIE DES INCIDENTS CONNUS ─────────────────────────
CHRONO = [                                         # inventaire validé le 29/11/2026 (valeurs masquées)
    ("2026-06-15", "Riemann_Lab (session 15/06)", "v", "Box en CGNAT IPv4 : pas d'IPv4 publique.", "Bastion PC4 en IPv6 SLAAC, endpoint DuckDNS AAAA, règle IPv6 manuelle sur la box.", "duck.sh (cron 5 min), pf UDP 51820"),
    ("2026-06-23", "Riemann_Lab (mémoire pc1_wireguard_remote)", "v", "PC1 hors LAN : Endpoint sur l'IP LAN, AllowedIPs sur PC4 seul.", "Endpoint = nom DuckDNS ; wg-quick@wg0 activé au boot.", "/etc/wireguard/wg0.conf ; systemctl enable wg-quick@wg0"),
    ("2026-07-05", "HR_ZETA 165/170 + wiki §4", "v", "Handshake OK mais aucune donnée : AllowedIPs vide pour le peer PC1 sur PC4.", "wg set en direct, puis retrait de la ligne wgaip en trop ; création de wg_auto.sh.", "wg set … allowed-ips ; scripts/wg_auto.sh"),
    ("2026-08-22", "HR_ZETA 259, 288–302 + wiki §2, §3, §5", "v", "Après migration de PC4 : aucun handshake. Règle IPv6 de la box périmée + forwarding=0 sur PC4.", "Règle box recalée ; forwarding réactivé ; enregistrement A DuckDNS supprimé.", "dig +short AAAA ; sysctl net.inet.ip.forwarding=1"),
    ("2026-08-30", "Wiki §8, HR_ZETA 306–307", "v", "Retour de déplacement : wg0 monté sans IP. 4 causes : boot trop tôt, reprise non fiable, collision 192.168.1.x, IP LAN en dur.", "AllowedIPs réduit au réseau VPN ; test de santé par ping ; ProxyJump ; After=network-online.target.", "wg_auto.sh v1 ; ssh -J"),
    ("2026-09-05", "HR_ZETA 308–314, wiki §9, Guide-WireGuard", "v", "Aucune IPv6 globale en déplacement : fausse piste opérateur, vraie cause Proton VPN.", "Proton OFF en déplacement ; garde IPv6 dans le script.", "scripts/wg_auto.sh v2 (23dce34) ; ip -6 addr show scope global"),
    ("2026-09-15", "RESAU_ZETA 003", "v", "Accès distant récurrent ; correctifs jump-host restés sur la branche C seule.", "Portés sur la branche IA (0fab5cd, c9f8f0e, 8d9e61a).", "~/.ssh/config (Match exec)"),
    ("2026-10-06", "Diagnostic PC1 ssh_bascule", "v", "Alias SSH expirent à distance alors que le tunnel est actif.", "Bascule automatique maison / voyage.", "Match exec + ProxyJump"),
    ("2026-10-19", "SITE_ZETA 001", "j", "Accès distant à PC1 via DuckDNS + Caddy + Authelia + ttyd.", "Piste non relue en détail.", "à vérifier"),
    ("2026-10-04", "RESAU_ZETA 017–027, purge identifiants", "v", "Adresses et token DuckDNS exposés dans le dépôt.", "Purge de 7 branches ; adresses déplacées dans un fichier local.", "~/.config/zeta/cluster_hosts.env"),
    ("2026-11-15", "Diagnostic PC4 tunnel-téléphone, wiki §10", "j", "Après rotation de clé : téléphone en 4G Rx 0. Cause retenue (non prouvée) : enregistrement A périmé préféré par l'appli Android.", "A effacé (clear=true) ; téléphone remis sur le nom DuckDNS. Cause du A revenu non élucidée.", "duck.sh ; dig ; appel DuckDNS clear=true"),
    ("2026-11-21", "O12 — ETAT_SECURITE_ZETA", "r", "En déplacement : PC1 rx 0 / tx 148, téléphone 4G sans handshake, wg_auto.sh boucle « tunnel MORT ». Côté PC1 tout est sain.", "AUCUNE. Hypothèse non prouvée : wg0 non remonté sur PC4 après redémarrage. Réparation à faire sur place.", "doas pfctl -sr | grep 51820 ; wg show ; comparer IPv6 et AAAA"),
]

# ───────────────────────── 7b. EXPORTS DE LA VUE COURANTE ─────────────────────────
ONGLETS = ("occ", "chr")                           # onglets du tableau : occurrences / chronologie
TRIS = ("date", "projet", "sev")                   # colonnes triables (mêmes clés que l'interface)
LIBELLES_SEV = {"r": "Rouge", "j": "Jaune", "v": "Vert", "n": "Gris"}           # onglet occurrences
LIBELLES_CHR = {"r": "Ouvert", "j": "À confirmer", "v": "Résolu", "n": "Résolu"}  # onglet chronologie

def parametres_vue(p):                             # paramètres d'URL -> vue courante validée
    q = p.get("q", [""])[0][:200]                  # recherche (longueur bornée)
    brut = p.get("sev", ["rjvn"])[0]               # couleurs cochées ; vide = aucune couleur affichée
    sev = "".join(c for c in "rjvn" if c in brut)  # on ne garde que r, j, v, n (ordre fixe)
    onglet = p.get("onglet", ["occ"])[0]
    tri = p.get("tri", ["date"])[0]
    sens = p.get("sens", ["-1"])[0]
    return {"q": q, "sev": sev,
            "onglet": onglet if onglet in ONGLETS else "occ",
            "tri": tri if tri in TRIS else "date",
            "sens": -1 if sens == "-1" else 1}     # -1 = décroissant (réglage par défaut)

def texte_brut(extrait_html):                      # extrait HTML (avec <mark>) -> texte simple
    t = re.sub(r"</?mark[^>]*>", "", extrait_html)  # retire le surlignage
    return html.unescape(t).replace(" ⏎ ", " ")     # décode les entités, aplatit les sauts de ligne

def cellule(texte, maxi=320):                      # texte sûr pour une cellule de tableau Markdown
    t = masquer(" ".join(str(texte).split()))      # une seule ligne + masquage de précaution
    t = t.replace("|", "¦")                        # jamais de « | » dans une cellule (barre brisée)
    return t if len(t) <= maxi else t[:maxi - 1] + "…"

def slug(texte):                                   # nom de fichier sûr : lettres, chiffres, tirets
    import unicodedata
    ascii_ = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9]+", "-", ascii_.lower()).strip("-")[:40]
    return s or "vue"

def donnees_export(vue):                           # données communes aux exports .md et .pdf
    infos = [("Onglet", "Chronologie des incidents" if vue["onglet"] == "chr" else "Occurrences trouvées")]
    if vue["onglet"] == "chr":                     # chronologie : ordre d'origine, filtre de couleur
        cles = ("date", "projet", "sev", "probleme", "solution", "cmd")
        brut = [dict(zip(cles, x)) for x in CHRONO if x[2] in vue["sev"]]
        lignes = [{"date": r["date"], "source": r["projet"], "sev": r["sev"],
                   "label": LIBELLES_CHR[r["sev"]], "probleme": r["probleme"],
                   "solution": r["solution"], "cmds": [c.strip() for c in r["cmd"].split(" ; ") if c.strip()]}
                  for r in brut]
        titre, slug_nom = "Chronologie des incidents d'accès distant", "chronologie"
        infos.append(("Incidents affichés", f"{len(lignes)} sur {len(CHRONO)}"))
    else:                                          # occurrences : recherche + filtre + tri courant
        res = rechercher(vue["q"])
        sel = [p for p in res["passages"] if p["sev"] in vue["sev"]]
        if vue["tri"] == "sev":                    # même logique de tri que l'interface
            cle = lambda p: "rjvn".index(p["sev"])
        else:
            cle = lambda p: str(p["projet"] if vue["tri"] == "projet" else p["date"])
        sel.sort(key=cle, reverse=(vue["sens"] == -1))
        lignes = []
        for p in sel:
            texte = texte_brut(p["extrait"])
            lignes.append({"date": p["date"], "source": f"{p['fichier']} l.{p['ligne']}", "sev": p["sev"],
                           "label": LIBELLES_SEV[p["sev"]],
                           "probleme": "" if p["sev"] == "v" else texte,    # vert = solution, le reste = problème
                           "solution": texte if p["sev"] == "v" else "", "cmds": p["cmds"]})
        titre = "Diagnostic — " + (vue["q"].strip() or "recherche vide")
        slug_nom = slug(vue["q"])
        infos.append(("Recherche", vue["q"].strip() or "—"))
        infos.append(("Termes cherchés", ", ".join(res["termes"]) or "—"))
        total = res.get("total", len(res["passages"]))
        infos.append(("Passages exportés", f"{len(lignes)} (sur {total} trouvés"
                      + (f", plafonné à {len(res['passages'])}" if res["tronque"] else "") + ")"))
        sens = "décroissant" if vue["sens"] == -1 else "croissant"
        infos.append(("Tri", f"{ {'date': 'date', 'projet': 'projet', 'sev': 'sévérité'}[vue['tri']] } ({sens})"))
    couleurs = ", ".join((LIBELLES_CHR if vue["onglet"] == "chr" else LIBELLES_SEV)[c]
                         for c in vue["sev"] if c != "n" or vue["onglet"] != "chr") or "aucune"
    infos.append(("Couleurs affichées", couleurs))
    compte = ({k: sum(1 for x in CHRONO if x[2] == k) for k in "rjv"} if vue["onglet"] == "chr"
              else dict(res["compte"], fichiers=res.get("fichiers", 0)))   # compteurs de l'en-tête (hors filtre)
    nom = f"diagnostic_{slug_nom}_{datetime.now().strftime('%Y%m%d')}"
    return {"titre": titre, "infos": infos, "lignes": lignes, "nom": nom, "compte": compte, "chr": vue["onglet"] == "chr"}

def exporter_md(vue):                              # vue courante -> (nom de fichier, texte Markdown)
    d = donnees_export(vue)
    jour = datetime.now().strftime("%Y-%m-%d")
    out = [f"# {cellule(d['titre'], 160)}", "",
           f"Vue exportée le {jour} depuis le tableau de bord local (lecture seule, valeurs sensibles masquées).",
           "La couleur est une heuristique de mots-clés, pas un verdict ; « problème » et « solution » sont déduits de la couleur.", ""]
    for cle, val in d["infos"]:
        out.append(f"- **{cle}** : {cellule(val, 200)}")
    out += ["", "## Tableau", ""]
    if not d["lignes"]:
        out.append("Aucun passage pour cette vue.")
    else:
        out += ["| N° | Date | Source | Sévérité | Problème | Solution |", "|---|---|---|---|---|---|"]
        for i, r in enumerate(d["lignes"], 1):
            out.append(f"| {i} | {cellule(r['date'])} | {cellule(r['source'])} | {r['label']} | "
                       f"{cellule(r['probleme'])} | {cellule(r['solution'])} |")
        avec = [(i, r) for i, r in enumerate(d["lignes"], 1) if r["cmds"]]
        if avec:                                   # commandes en blocs de code, rattachées au numéro de ligne
            out += ["", "## Commandes et scripts cités", "", "Chaque bloc porte le numéro de la ligne du tableau.", ""]
            for i, r in avec:
                out += [f"**N° {i}** — {cellule(r['source'], 120)}", "", "```bash"]
                out += [masquer(c).replace("```", "’’’") for c in r["cmds"]]
                out += ["```", ""]
    out += ["", "---"]
    n = len(out) + 1                               # + la ligne de pied de page elle-même
    out.append(f"*Mis à jour le {jour} — {n} lignes*")
    return d["nom"] + ".md", "\n".join(out) + "\n"


def exporter_pdf(vue):                             # vue courante -> (nom de fichier, octets PDF) ; ReportLab requis
    from reportlab.lib.pagesizes import A4, landscape      # import tardif : le reste du script marche sans ReportLab
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, KeepTogether, Flowable
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    import io
    from xml.sax.saxutils import escape
    d = donnees_export(vue)
    jour = datetime.now().strftime("%Y-%m-%d")
    police, gras, mono = "Helvetica", "Helvetica-Bold", "Courier"
    dv = Path("/usr/share/fonts/truetype/dejavu")  # DejaVu : couvre accents et symboles (sinon Helvetica)
    if (dv / "DejaVuSans.ttf").exists() and (dv / "DejaVuSans-Bold.ttf").exists() and (dv / "DejaVuSansMono.ttf").exists():
        pdfmetrics.registerFont(TTFont("DJ", str(dv / "DejaVuSans.ttf")))
        pdfmetrics.registerFont(TTFont("DJB", str(dv / "DejaVuSans-Bold.ttf")))
        pdfmetrics.registerFont(TTFont("DJM", str(dv / "DejaVuSansMono.ttf")))
        pdfmetrics.registerFontFamily("DJ", normal="DJ", bold="DJB", italic="DJ", boldItalic="DJB")   # rend <b> opérant
        police, gras, mono = "DJ", "DJB", "DJM"
    FOND, CARTE, BORD, TXT, GRIS = (colors.HexColor(x) for x in ("#14171c", "#1d2128", "#323946", "#e6e9ef", "#9aa3b2"))
    COUL = {"r": "#ff6b6b", "j": "#f2b84b", "v": "#5fd07a", "n": "#9aa3b2"}   # mêmes couleurs que le mode sombre du tableau
    def sur(t, maxi=320):                          # texte sûr : masqué, une ligne, échappé pour ReportLab
        return escape(cellule(t, maxi))
    class Pastille(Flowable):                      # puce arrondie de sévérité, comme .pill du tableau de bord
        def __init__(self, texte, coul):
            super().__init__(); self.texte, self.coul = texte, coul
            self.width, self.height = pdfmetrics.stringWidth(texte, gras, 7) + 14, 12
        def wrap(self, *a): return self.width, self.height
        def draw(self):
            self.canv.setFillColor(colors.HexColor(self.coul)); self.canv.roundRect(0, 0, self.width, 12, 6, stroke=0, fill=1)
            self.canv.setFillColor(FOND); self.canv.setFont(gras, 7); self.canv.drawCentredString(self.width / 2, 3.3, self.texte)
    st = lambda nom, **kw: ParagraphStyle(nom, **{"fontName": police, "textColor": TXT, **kw})   # défauts surchargeables
    s_titre = st("t", fontName=gras, fontSize=17, leading=21, spaceAfter=3)
    s_info = st("i", fontSize=8.5, leading=11.5, textColor=GRIS)
    s_h2 = st("h", fontName=gras, fontSize=12, leading=15, spaceBefore=8, spaceAfter=4)
    s_cel = st("c", fontSize=7.4, leading=9.4)
    s_ent = st("e", fontName=gras, fontSize=7.8, leading=10)
    s_cmd = ParagraphStyle("m", fontName=mono, fontSize=7.2, leading=9, textColor=TXT, backColor=CARTE,
                           borderPadding=3, leftIndent=6, spaceAfter=3)
    el = [Paragraph(sur(d["titre"], 160), s_titre),
          Paragraph("Vue exportée le %s depuis le tableau de bord local (lecture seule, valeurs sensibles masquées). "
                    "La couleur est une heuristique de mots-clés, pas un verdict ; « problème » et « solution » sont déduits de la couleur." % jour, s_info)]
    for cle, val in d["infos"]:
        el.append(Paragraph("<b>%s</b> : %s" % (escape(cle), sur(val, 200)), s_info))
    cp = d["compte"]                               # tuiles-compteurs de l'en-tête (rouge / jaune / vert / gris / occurrences)
    tuiles = [("r", "Ouvert" if d["chr"] else "Rouge"), ("j", "À confirmer" if d["chr"] else "Jaune"), ("v", "Résolu" if d["chr"] else "Vert")]
    if not d["chr"]:
        tuiles.append(("n", "Gris"))
    cel = [Paragraph('<font size="15"><b>%d</b></font><br/><font size="7" color="#9aa3b2">%s — %s</font>'
                     % (cp.get(k, 0), lib, "incidents" if d["chr"] else "passages"), ParagraphStyle("tc", parent=s_cel, leading=16)) for k, lib in tuiles]
    if not d["chr"]:
        cel.append(Paragraph('<font size="16"><b>%d</b></font><br/><font size="7" color="#9aa3b2">occurrences · %d fichiers</font>'
                             % (cp.get("occ", 0), cp.get("fichiers", 0)), s_cel))
    tt = Table([cel], colWidths=[110] * len(cel), rowHeights=[38], hAlign="LEFT")
    cs = [("BACKGROUND", (0, 0), (-1, -1), CARTE), ("BOX", (0, 0), (-1, -1), 0.25, BORD), ("INNERGRID", (0, 0), (-1, -1), 6, FOND),
          ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LEFTPADDING", (0, 0), (-1, -1), 9), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
    for i, (k, _) in enumerate(tuiles):
        cs.append(("LINEBEFORE", (i, 0), (i, 0), 4, colors.HexColor(COUL[k])))
    if not d["chr"]:
        cs.append(("LINEBEFORE", (len(tuiles), 0), (len(tuiles), 0), 4, GRIS))
    tt.setStyle(TableStyle(cs))
    el += [Spacer(1, 6), tt, Spacer(1, 2)]
    el.append(Paragraph("Tableau", s_h2))
    if not d["lignes"]:
        el.append(Paragraph("Aucun passage pour cette vue.", s_cel))
    else:
        data = [[Paragraph(x, s_ent) for x in ("N°", "Date", "Source", "Sévérité", "Problème", "Solution")]]
        for i, r in enumerate(d["lignes"], 1):
            data.append([Paragraph(str(i), s_cel), Paragraph(sur(r["date"]), s_cel), Paragraph(sur(r["source"]), s_cel),
                         Pastille(r["label"], COUL[r["sev"]]),
                         Paragraph(sur(r["probleme"]), s_cel), Paragraph(sur(r["solution"]), s_cel)])
        larg = [26, 62, 120, 66, 262, 242]         # total 778 pt = largeur utile d'un A4 paysage (marges 32)
        t = Table(data, colWidths=larg, repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), BORD), ("BACKGROUND", (0, 1), (-1, -1), CARTE),
                               ("ROWBACKGROUNDS", (0, 1), (-1, -1), [CARTE, colors.HexColor("#191d24")]),
                               ("LINEBELOW", (0, 0), (-1, -1), 0.25, BORD), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        el.append(t)
        avec = [(i, r) for i, r in enumerate(d["lignes"], 1) if r["cmds"]]
        if avec:
            el.append(Paragraph("Commandes et scripts cités", s_h2))
            for i, r in avec:
                bloc = [Paragraph("<b>N° %d</b> — %s" % (i, sur(r["source"], 120)), s_info)]
                bloc += [Paragraph(escape(masquer(c))[:600].replace(" ", "&nbsp;"), s_cmd) for c in r["cmds"]]
                el.append(KeepTogether(bloc))
    n = len(d["lignes"])
    def fond(canv, doc):                           # fond sombre + pied de page (date, nombre de lignes, page)
        canv.saveState()
        canv.setFillColor(FOND)
        canv.rect(0, 0, doc.pagesize[0], doc.pagesize[1], stroke=0, fill=1)
        canv.setFillColor(GRIS)
        canv.setFont(police, 7.5)
        canv.drawString(32, 16, "Mis à jour le %s — %d ligne%s du tableau" % (jour, n, "s" if n > 1 else ""))
        canv.drawRightString(doc.pagesize[0] - 32, 16, "Page %d" % doc.page)
        canv.restoreState()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=32, rightMargin=32, topMargin=28, bottomMargin=34,
                            title=cellule(d["titre"], 120), author="Tableau de bord diagnostic Zêta")
    doc.build(el, onFirstPage=fond, onLaterPages=fond)
    return d["nom"] + ".pdf", buf.getvalue()

# ───────────────────────── 8. PAGES HTML ─────────────────────────
CSS = """
:root{--r:#c62828;--j:#b26a00;--v:#2e7d32;--n:#6b7280;--bg:#f6f7f9;--card:#fff;--bd:#d9dde3;--tx:#1f2430}
@media(prefers-color-scheme:dark){:root{--bg:#14171c;--card:#1d2128;--bd:#323946;--tx:#e6e9ef;--r:#ff6b6b;--j:#f2b84b;--v:#5fd07a;--n:#9aa3b2}}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 system-ui,sans-serif;background:var(--bg);color:var(--tx)}
mark{padding:0 2px;border-radius:3px;color:inherit}
mark.r{background:color-mix(in srgb,var(--r) 35%,transparent)}mark.j{background:color-mix(in srgb,var(--j) 40%,transparent)}
mark.v{background:color-mix(in srgb,var(--v) 35%,transparent)}mark.n{background:color-mix(in srgb,var(--n) 30%,transparent)}
.pill{display:inline-block;padding:1px 9px;border-radius:99px;font-size:12px;font-weight:600;color:#fff}
.pill.r{background:var(--r)}.pill.j{background:var(--j)}.pill.v{background:var(--v)}.pill.n{background:var(--n)}
"""

INDEX_HTML = """<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tableau de bord — diagnostic Zêta</title><style>__CSS__
header{padding:18px 24px 8px}h1{margin:0 0 4px;font-size:22px}.sub{color:var(--n);font-size:13px}
.search{display:flex;gap:8px;padding:8px 24px}.search input{flex:1;font-size:17px;padding:10px 14px;border:2px solid var(--bd);border-radius:10px;background:var(--card);color:var(--tx)}
.search button{font-size:16px;padding:10px 20px;border:0;border-radius:10px;background:#2f5fd0;color:#fff;cursor:pointer}
.chips{padding:0 24px 8px;display:flex;gap:6px;flex-wrap:wrap;align-items:center}.chip{border:1px solid var(--bd);background:var(--card);color:var(--tx);padding:3px 11px;border-radius:99px;cursor:pointer;font-size:13px}
.tiles{display:flex;gap:12px;padding:6px 24px;flex-wrap:wrap}.tile{background:var(--card);border:1px solid var(--bd);border-left:8px solid var(--n);border-radius:10px;padding:8px 18px;min-width:150px;cursor:pointer}
.tile b{font-size:28px;display:block}.tile span{font-size:12px;color:var(--n)}.tile.r{border-left-color:var(--r)}.tile.j{border-left-color:var(--j)}.tile.v{border-left-color:var(--v)}
.tile.off{opacity:.4}.tabs{padding:6px 24px;display:flex;gap:6px}.tab{padding:6px 14px;border:1px solid var(--bd);border-radius:8px 8px 0 0;background:var(--card);cursor:pointer}.tab.on{font-weight:700;border-bottom-color:var(--card);background:var(--card)}
.wrap{padding:0 24px 40px;overflow-x:auto}table{border-collapse:collapse;width:100%;background:var(--card);border:1px solid var(--bd)}
th,td{border-bottom:1px solid var(--bd);padding:7px 9px;vertical-align:top;text-align:left}th{position:sticky;top:0;background:var(--card);cursor:pointer;font-size:13px;z-index:1}
td.x{font-size:13.5px;overflow-wrap:anywhere}td.s{width:170px;max-width:170px;font-size:12.5px}td.s .nom{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere;line-height:1.3}td.d{white-space:nowrap;width:86px}table{table-layout:auto}td.c code{display:block;font-size:12px;white-space:pre-wrap;word-break:break-word}
.dl{display:flex;gap:8px;align-items:center;margin-top:8px}.dl button{font-size:14px;padding:6px 14px;border:1px solid var(--bd);border-radius:8px;background:var(--card);color:var(--tx);cursor:pointer}.dl button:hover{border-color:#2f5fd0}
.legend{padding:4px 24px 8px;font-size:12.5px;color:var(--n)}a{color:#2f5fd0}.msg{padding:14px 24px}
</style></head><body>
<header><h1>Tableau de bord — diagnostic du cluster Zêta</h1>
<div class="sub">Lecture seule · valeurs sensibles masquées · écoute uniquement sur 127.0.0.1</div>
<div class="dl"><button id="dlmd" type="button">Télécharger .md</button><button id="dlpdf" type="button">Télécharger .pdf</button><span class="sub">vue courante : recherche, couleurs, onglet, tri</span></div></header>
<form class="search" id="f"><input id="q" autofocus placeholder="ex : analyse souci de WireGuard"><button>Analyser</button></form>
<div class="chips">Exemples :
<span class="chip" data-q="analyse souci de WireGuard">WireGuard</span><span class="chip" data-q="duckdns">DuckDNS</span>
<span class="chip" data-q="endpoint">endpoint</span><span class="chip" data-q="handshake">handshake</span>
<span class="chip" data-q="ipv6">IPv6</span><span class="chip" data-q="proton">Proton VPN</span><span class="chip" data-q="O12">O12</span></div>
<div class="tiles" id="tiles"></div>
<div class="legend"><span class="pill r">Rouge</span> actif / non résolu · <span class="pill j">Jaune</span> incertain ou incident décrit puis corrigé (à lire) ·
<span class="pill v">Vert</span> résolu · <span class="pill n">Gris</span> information. Clic sur une tuile = filtre. Clic sur une ligne = fichier complet surligné.</div>
<div class="tabs"><div class="tab on" data-t="occ">Occurrences trouvées</div><div class="tab" data-t="chr">Chronologie des incidents (12)</div></div>
<div class="wrap" id="msg"></div><div class="wrap" id="tab"></div>
<script>
const NOM={r:'Rouge',j:'Jaune',v:'Vert',n:'Gris'};let D=null,CH=null,filtre=new Set(['r','j','v','n']),tri=['date',-1],onglet='occ';
const $=s=>document.querySelector(s);
const esc=t=>t.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function chercher(q){$('#q').value=q;$('#msg').innerHTML='<div class="msg">Analyse en cours…</div>';
 const r=await fetch('/api/search?q='+encodeURIComponent(q));D=await r.json();D.q=q;history.replaceState(null,'','?q='+encodeURIComponent(q));rendre();}
function tuiles(){const c=(D&&D.compte)||{r:0,j:0,v:0,n:0,occ:0};
 $('#tiles').innerHTML=['r','j','v','n'].map(k=>`<div class="tile ${k} ${filtre.has(k)?'':'off'}" data-k="${k}"><b>${c[k]||0}</b><span>${NOM[k]} — passages</span></div>`).join('')+
 `<div class="tile"><b>${c.occ||0}</b><span>occurrences · ${D?D.fichiers:0} fichiers</span></div>`;
 document.querySelectorAll('.tile[data-k]').forEach(t=>t.onclick=()=>{const k=t.dataset.k;filtre.has(k)?filtre.delete(k):filtre.add(k);rendre();});}
function rendre(){tuiles();onglet=='occ'?occ():chr();}
function occ(){if(!D){$('#msg').innerHTML='<div class="msg">Tapez un problème (ex. « analyse souci de WireGuard ») puis Entrée.</div>';$('#tab').innerHTML='';return;}
 let L=D.passages.filter(p=>filtre.has(p.sev));const [cle,sens]=tri;
 L.sort((a,b)=>{const x=cle=='sev'?'rjvn'.indexOf(a.sev)-'rjvn'.indexOf(b.sev):String(a[cle]).localeCompare(String(b[cle]));return x*(cle=='date'?sens:(sens||1));});
 $('#msg').innerHTML=`<div class="msg">Termes cherchés : <b>${D.termes.map(esc).join(', ')||'—'}</b> · ${L.length} passage(s) affiché(s)${D.tronque?` (plafonné à ${D.passages.length} sur ${D.total})`:''}</div>`;
 $('#tab').innerHTML='<table><thead><tr><th data-c="date">Date</th><th data-c="projet">Projet / source</th><th data-c="sev">Sévérité</th><th>Extrait (problème / solution)</th><th>Commande / script</th><th>Occ.</th></tr></thead><tbody>'+
 L.map(p=>`<tr><td class="d">${esc(p.date)}</td><td class="s"><div class="nom" title="${esc(p.fichier)}">${esc(p.fichier)}</div><a target="_blank" href="/view?f=${p.fid}&q=${encodeURIComponent(D.q)}&l=${p.ligne}">ligne ${p.ligne} ↗</a></td>
 <td><span class="pill ${p.sev}">${NOM[p.sev]}</span></td><td class="x">${p.extrait}</td><td class="c">${p.cmds.map(c=>'<code>'+esc(c)+'</code>').join('')}</td><td>${p.occ}</td></tr>`).join('')+'</tbody></table>';
 document.querySelectorAll('th[data-c]').forEach(h=>h.onclick=()=>{tri=[h.dataset.c,tri[0]==h.dataset.c?-tri[1]:1];occ();});}
async function chr(){if(!CH)CH=await (await fetch('/api/chrono')).json();$('#msg').innerHTML='<div class="msg">Incidents WireGuard / endpoint / DuckDNS recensés (inventaire du 29/11/2026). Source des détails : wiki « Diagnostic-WireGuard-Hotspot » et « Guide-WireGuard-Acces-Distant ».</div>';
 $('#tab').innerHTML='<table><thead><tr><th>Date</th><th>Projet / source</th><th>Statut</th><th>Problème</th><th>Solution</th><th>Commande / script</th></tr></thead><tbody>'+
 CH.filter(x=>filtre.has(x.sev)).map(x=>`<tr><td class="d">${x.date}</td><td class="s"><div class="nom" title="${esc(x.projet)}">${esc(x.projet)}</div></td><td><span class="pill ${x.sev}">${x.sev=='r'?'Ouvert':x.sev=='j'?'À confirmer':'Résolu'}</span></td><td class="x">${esc(x.probleme)}</td><td class="x">${esc(x.solution)}</td><td class="c"><code>${esc(x.cmd)}</code></td></tr>`).join('')+'</tbody></table>';}
function exportVue(ext){const q=D?D.q:$('#q').value;const sev=['r','j','v','n'].filter(k=>filtre.has(k)).join('');
 location.href='/export.'+ext+'?q='+encodeURIComponent(q)+'&sev='+sev+'&onglet='+onglet+'&tri='+tri[0]+'&sens='+(tri[1]==-1?-1:1);}
$('#dlmd').onclick=()=>exportVue('md');$('#dlpdf').onclick=()=>exportVue('pdf');
document.querySelectorAll('.tab').forEach(t=>t.onclick=()=>{document.querySelectorAll('.tab').forEach(x=>x.classList.remove('on'));t.classList.add('on');onglet=t.dataset.t;rendre();});
$('#f').onsubmit=e=>{e.preventDefault();chercher($('#q').value);};
document.querySelectorAll('.chip').forEach(c=>c.onclick=()=>chercher(c.dataset.q));
const q0=new URLSearchParams(location.search).get('q');rendre();if(q0)chercher(q0);
</script></body></html>""".replace("__CSS__", CSS)

def page_vue(fid, requete, ligne_cible):           # fichier complet, hits surlignés, compteurs, navigation
    chemin, nom = REGISTRE[fid]
    libelles, rx = expanser(requete)
    lignes, _ = lire(chemin)
    ps = passages_fichier(chemin, rx, "") if rx else []
    sev_ligne = {}                                 # ligne -> (sévérité, numéro de passage)
    for n, p in enumerate(ps, 1):
        for i in range(p["s"], p["e"] + 1):
            sev_ligne[i] = (p["sev"], n)
    compte = {k: sum(1 for p in ps if p["sev"] == k) for k in "rjvn"}
    occ = sum(p["occ"] for p in ps)
    debuts = {p["s"]: (n, p) for n, p in enumerate(ps, 1)}
    corps = []
    for i, l in enumerate(lignes):
        sev, n = sev_ligne.get(i, ("", 0))
        badge = ""
        if i in debuts:                            # badge compteur en tête de chaque passage
            nn, p = debuts[i]
            badge = f'<span class="bd {p["sev"]}" id="p{nn}">#{nn} · {p["occ"]} occ.</span>'
        contenu = surligner(l, rx, sev or "n") if rx and sev else html.escape(l)
        corps.append(f'<div class="L {"p"+sev if sev else ""}" id="L{i+1}"><span class="n">{i+1}</span>{badge}<span class="t">{contenu}</span></div>')
    q_attr = html.escape(requete)
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>{html.escape(nom)}</title><style>{CSS}
#bar{{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:2px solid var(--bd);padding:8px 16px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}}
#bar b.f{{font-size:15px}}#bar button{{padding:4px 12px;border:1px solid var(--bd);background:var(--bg);color:var(--tx);border-radius:7px;cursor:pointer}}
.cnt{{display:inline-block;min-width:34px;text-align:center;padding:2px 10px;border-radius:8px;color:#fff;font-weight:700}}
.cnt.r{{background:var(--r)}}.cnt.j{{background:var(--j)}}.cnt.v{{background:var(--v)}}.cnt.n{{background:var(--n)}}
.L{{display:flex;gap:10px;font:13px/1.55 ui-monospace,monospace;padding:0 12px;white-space:pre-wrap;word-break:break-word}}
.L .n{{color:var(--n);min-width:46px;text-align:right;user-select:none}}.L .t{{flex:1}}
.L.pr{{background:color-mix(in srgb,var(--r) 10%,transparent);border-left:4px solid var(--r)}}
.L.pj{{background:color-mix(in srgb,var(--j) 10%,transparent);border-left:4px solid var(--j)}}
.L.pv{{background:color-mix(in srgb,var(--v) 10%,transparent);border-left:4px solid var(--v)}}
.L.pn{{background:color-mix(in srgb,var(--n) 8%,transparent);border-left:4px solid var(--n)}}
.bd{{color:#fff;border-radius:6px;padding:0 7px;font-size:11px;font-weight:700;align-self:flex-start;white-space:nowrap}}
.bd.r{{background:var(--r)}}.bd.j{{background:var(--j)}}.bd.v{{background:var(--v)}}.bd.n{{background:var(--n)}}
.cur{{outline:3px solid #2f5fd0;outline-offset:-3px}}</style></head><body>
<div id="bar"><b class="f">{html.escape(nom)}</b>
<span>Rouge <span class="cnt r">{compte['r']}</span></span><span>Jaune <span class="cnt j">{compte['j']}</span></span>
<span>Vert <span class="cnt v">{compte['v']}</span></span><span>Gris <span class="cnt n">{compte['n']}</span></span>
<span>{len(ps)} passage(s) · {occ} occurrence(s) de « {q_attr} »</span>
<button id="pv">◀ précédent</button><span id="pos">–</span><button id="nx">suivant ▶</button>
<a href="/?q={html.escape(requete)}">← tableau</a></div>
{''.join(corps)}
<script>
const P=[...document.querySelectorAll('.bd')];let i=-1;
function aller(k){{if(!P.length)return;i=(k+P.length)%P.length;P.forEach(x=>x.parentNode.classList.remove('cur'));
 const e=P[i].parentNode;e.classList.add('cur');e.scrollIntoView({{block:'center'}});document.getElementById('pos').textContent=(i+1)+' / '+P.length;}}
document.getElementById('nx').onclick=()=>aller(i+1);document.getElementById('pv').onclick=()=>aller(i-1);
addEventListener('keydown',e=>{{if(e.key=='n')aller(i+1);if(e.key=='p')aller(i-1);}});
const cible={int(ligne_cible)};let d=0;P.forEach((x,k)=>{{const l=+x.parentNode.id.slice(1);if(l<=cible)d=k;}});aller(d);
</script></body></html>"""

# ───────────────────────── 9. SERVEUR ─────────────────────────
class Handler(BaseHTTPRequestHandler):
    port = 8765

    def _envoyer(self, code, contenu, type_="text/html; charset=utf-8", entetes=None):
        donnees = contenu.encode("utf-8") if isinstance(contenu, str) else contenu
        self.send_response(code)
        self.send_header("Content-Type", type_)
        self.send_header("Content-Length", str(len(donnees)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for cle, val in (entetes or {}).items():             # en-têtes facultatifs (téléchargement)
            self.send_header(cle, val)
        self.end_headers()
        self.wfile.write(donnees)

    def do_GET(self):                              # toutes les routes sont en lecture seule
        hote = self.headers.get("Host", "")
        if hote not in (f"127.0.0.1:{self.port}", f"localhost:{self.port}"):
            return self._envoyer(403, "Hôte refusé")           # anti DNS-rebinding
        url = urlparse(self.path)
        p = parse_qs(url.query, keep_blank_values=True)
        if url.path == "/":
            return self._envoyer(200, INDEX_HTML)
        if url.path == "/api/search":
            return self._envoyer(200, json.dumps(rechercher(p.get("q", [""])[0]), ensure_ascii=False),
                                 "application/json; charset=utf-8")
        if url.path == "/api/chrono":
            cles = ("date", "projet", "sev", "probleme", "solution", "cmd")
            return self._envoyer(200, json.dumps([dict(zip(cles, x)) for x in CHRONO], ensure_ascii=False),
                                 "application/json; charset=utf-8")
        if url.path == "/export.md":                       # export Markdown de la vue courante
            nom, contenu = exporter_md(parametres_vue(p))
            return self._envoyer(200, contenu, "text/markdown; charset=utf-8",
                                 {"Content-Disposition": f'attachment; filename="{nom}"'})
        if url.path == "/export.pdf":                      # export PDF de la vue courante (ReportLab)
            try:
                nom, contenu = exporter_pdf(parametres_vue(p))
            except ImportError:                    # ReportLab absent : on le dit, sans rien installer
                return self._envoyer(501, "ReportLab est absent de cet interpréteur Python. Lancer le tableau avec zeta_env (alias zeta-diag).",
                                     "text/plain; charset=utf-8")
            return self._envoyer(200, contenu, "application/pdf",
                                 {"Content-Disposition": f'attachment; filename="{nom}"'})
        if url.path == "/view":
            fid = p.get("f", [""])[0]
            if fid not in REGISTRE:
                lister_fichiers()                  # le registre est reconstruit si le serveur a redémarré
            if fid not in REGISTRE:
                return self._envoyer(404, "Fichier inconnu")
            try:
                ligne = int(p.get("l", ["1"])[0])
            except ValueError:
                ligne = 1
            return self._envoyer(200, page_vue(fid, p.get("q", [""])[0], ligne))
        return self._envoyer(404, "Introuvable")

    def log_message(self, *args):                  # pas de journal d'accès bavard
        pass

def main():
    ap = argparse.ArgumentParser(description="Tableau de bord de diagnostic Zêta (lecture seule)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--q", default="", help="recherche initiale")
    ap.add_argument("--ouvrir", action="store_true", help="ouvre le navigateur par défaut")
    a = ap.parse_args()
    Handler.port = a.port
    lister_fichiers()
    url = f"http://127.0.0.1:{a.port}/" + (f"?q={a.q}" if a.q else "")
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)   # liaison locale uniquement
    except OSError as e:                           # port déjà pris : en général, le tableau tourne déjà
        if a.ouvrir:
            print(f"Tableau déjà en cours sur le port {a.port} : ouverture de la page ({url})")
            webbrowser.open(url)
            return
        sys.exit(f"Port {a.port} indisponible : {e}")
    print(f"Tableau de bord Zêta : {url}   ({len(REGISTRE)} fichiers indexés, Ctrl+C pour arrêter)")
    if a.ouvrir:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt.")

if __name__ == "__main__":
    main()
