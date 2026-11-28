#!/usr/bin/env python3
"""Interface web : colle une URL YouTube anglaise, obtiens la traduction française.

Lancement : ANTHROPIC_API_KEY=*** ./venv/bin/python app.py  puis http://127.0.0.1:5000
"""
import datetime  # date commune aux fichiers d'une fiche
import os  # clé API
import re  # validation de l'identifiant de vidéo
import subprocess  # PDF de la fiche par le venv du projet
import threading  # traduction en tâche de fond
import uuid  # identifiants de tâches

import io  # MP3 en mémoire

import anthropic  # SDK Claude
from flask import Flask, jsonify, request, send_file  # micro-serveur web

import fiche  # fiche de cours (un seul appel API par vidéo)
import noms  # nom de base commun des fichiers d'une vidéo
import jauge  # jauge locale de consommation (estimation)
import audio_mp3 as am  # synthèse vocale locale (Piper) -> MP3
import traduire_video as tv  # logique de traduction partagée avec la ligne de commande

app = Flask(__name__)
TACHES = {}  # id de tâche -> état (progression, résultat, erreur)

PAGE = r"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Traducteur de vidéo EN → FR</title>
<style>
 body{font-family:system-ui,sans-serif;max-width:760px;margin:2rem auto;padding:0 1rem;color:#222}
 h1{font-size:1.5rem} form{display:flex;gap:.5rem} input{flex:1;padding:.6rem;font-size:1rem}
 button{padding:.6rem 1rem;font-size:1rem;cursor:pointer} progress{width:100%;margin:1rem 0}
 #texte{white-space:pre-wrap;background:#f6f6f6;padding:1rem;border-radius:6px;max-height:55vh;overflow:auto}
 .err{color:#b00020} a.dl{margin-right:1rem}
 #jbarre{height:.7rem;background:#e6e6e6;border-radius:4px;overflow:hidden;margin:.2rem 0}
 #jrempli{height:100%;width:0;background:#2e7d32}
 #jauge{font-size:.85rem;margin:.6rem 0}
</style></head><body>
<h1>Traducteur de vidéo YouTube : anglais → français</h1>
<div id="jauge" title="Estimation locale : la facture réelle est dans la Console">
<div id="jbarre"><div id="jrempli"></div></div>
<span id="jtxt">Jauge…</span> <button type="button" id="jrec">Recalibrer</button>
<span id="jform" hidden><input id="jmont" type="number" step="0.01" min="0" placeholder="Montant Console (US$)" style="width:12rem"> <button type="button" id="jok">Valider</button></span>
</div>
<p id="jconf" class="err" hidden><span id="jconft"></span> <button type="button" id="jgo">Continuer quand même</button></p>
<form id="f"><input id="url" placeholder="https://www.youtube.com/watch?v=…" required>
<input id="max" type="number" min="1" placeholder="Essai : N premiers segments" title="Vide = vidéo entière" style="flex:0 0 14rem">
<button>Traduire</button> <button type="button" id="bt" title="Gratuit : aucun appel à l'API">Transcrire</button> <button type="button" id="bf" title="PAYANT : 1 appel API (modèle de fiche), après la transcription gratuite">Créer la fiche</button></form>
<p style="font-size:.85rem;color:#555">Marque-page : glisse ce lien dans ta barre de favoris, puis clique-le sur une page YouTube : <a id="bkm" href="javascript:void(window.open('http://127.0.0.1:5000/?url='+encodeURIComponent(location.href)))">Envoyer à Zeta</a></p>
<progress id="p" value="0" max="100" hidden></progress>
<p id="msg"></p>
<p>Ou charger une traduction déjà téléchargée (.md ou .srt) : <input type="file" id="fic" accept=".md,.srt,.txt"></p>
<div id="trans" hidden><p id="tinfo"></p><div id="ttexte" style="white-space:pre-wrap;background:#f6f6f6;padding:1rem;border-radius:6px;max-height:45vh;overflow:auto"></div></div>
<div id="fich" hidden><p id="finfo"></p><p id="favert" class="err"></p><div id="ftexte" style="white-space:pre-wrap;background:#f6f6f6;padding:1rem;border-radius:6px;max-height:45vh;overflow:auto"></div></div>
<div id="res" hidden>
<p id="voix"><button id="bl" type="button">▶ Écouter</button> <button id="bp" type="button">⏸ Pause</button>
<button id="bs" type="button">⏹ Arrêter</button> Vitesse
<select id="vit"><option value="0.9">0,9×</option><option value="1" selected>1×</option><option value="1.15">1,15×</option><option value="1.3">1,3×</option></select>
<span id="vinfo"></span></p>
<p><button id="bm" type="button">🎧 Créer le MP3</button> <span id="minfo"></span> <a id="dmp3" hidden>Télécharger .mp3</a></p>
<p><a class="dl" id="dsrt" download="traduction_fr.srt">Télécharger .srt</a>
<a class="dl" id="dmd" download="traduction_fr.md">Télécharger .md</a></p><div id="texte"></div></div>
<script>
const $=i=>document.getElementById(i);
$('f').onsubmit=async e=>{
  repriseBudget=()=>$('f').requestSubmit();
  e.preventDefault(); $('res').hidden=true; $('msg').className=''; $('msg').textContent='Démarrage…'; $('p').hidden=false; $('p').value=0;
  const r=await fetch('/api/lancer',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:$('url').value,max:$('max').value,confirme:confirmeBudget})});
  confirmeBudget=false; $('jconf').hidden=true;  // la confirmation ne vaut que pour UN lancement
  const j=await r.json();
  if(!r.ok){
    if(j.confirmation_requise){$('p').hidden=true;$('msg').textContent='';$('jconft').textContent=j.erreur;$('jconf').hidden=false;return}
    fin(j.erreur);return}
  const t=setInterval(async()=>{
    const s=await (await fetch('/api/etat/'+j.id)).json();
    jauge();  // rafraîchit la barre pendant la traduction
    if(s.erreur){clearInterval(t);fin(s.erreur);return}
    if(s.total){$('p').value=100*s.fait/s.total;$('msg').textContent=`Traduction : ${s.fait}/${s.total} segments`}
    if(s.fini){clearInterval(t);$('p').hidden=true;
      $('msg').textContent=s.manquants?`Terminé (${s.manquants} segment(s) laissé(s) en anglais).`:'Terminé.';
      afficher(s.md);
      idVideo=s.video_id; baseNom=s.base;  // pour nommer le MP3 et les téléchargements
      $('dsrt').download=baseNom+'_fr.srt'; $('dmd').download=baseNom+'_fr.md';
      $('dsrt').href=URL.createObjectURL(new Blob([s.srt],{type:'text/plain'}));
      $('dmd').href=URL.createObjectURL(new Blob([s.md],{type:'text/markdown'}));}
  },1500);
};
let idVideo=null, baseNom=null;  // id et base de la vidéo traduite (null : texte chargé depuis un fichier)
let lignes=[], file=[], idx=0;                       // lignes françaises, file de lecture, position
function afficher(md){                               // affiche le texte et mémorise les lignes à lire
  lignes=md.split('\n').map(l=>l.replace(/^\*\*\[\d+:\d+\]\*\*\s*/,'').trim()).filter(l=>l&&!l.startsWith('#'));
  $('texte').textContent=md; $('res').hidden=false;}
function depuisSrt(t){                               // extrait le texte d'un .srt (sans numéros ni horodatages)
  return t.split('\n').map(l=>l.trim()).filter(l=>l&&!/^\d+$/.test(l)&&!/-->/.test(l)).join('\n');}
$('fic').onchange=async e=>{ idVideo=null; baseNom=null; $('dsrt').download='traduction_fr.srt'; $('dmd').download='traduction_fr.md';  // texte venu d'un fichier : aucun id de vidéo
                          // charge un fichier déjà téléchargé
  const f=e.target.files[0]; if(!f) return; const t=await f.text();
  afficher(f.name.endsWith('.srt')?depuisSrt(t):t); $('msg').textContent='Fichier chargé : '+f.name;};
function morceaux(ls){                               // regroupe en phrases (<180 car.) pour une lecture fluide
  const out=[]; let cur='';
  for(const l of ls){cur+=(cur?' ':'')+l; if(/[.?!…»]$/.test(l)||cur.length>180){out.push(cur);cur=''}}
  if(cur) out.push(cur); return out;}
function suivant(){                                  // lit le morceau suivant
  if(idx>=file.length) return;
  const u=new SpeechSynthesisUtterance(file[idx++]); u.lang='fr-FR';
  const v=speechSynthesis.getVoices().find(v=>v.lang.toLowerCase().startsWith('fr')); if(v) u.voice=v;
  u.rate=parseFloat($('vit').value); u.onend=suivant; window._u=u;   // _u évite le ramasse-miettes de Chrome
  speechSynthesis.speak(u);}
$('bl').onclick=()=>{speechSynthesis.cancel(); file=morceaux(lignes); idx=0; suivant();};
$('bp').onclick=()=>{if(speechSynthesis.paused){speechSynthesis.resume();$('bp').textContent='⏸ Pause'}
  else{speechSynthesis.pause();$('bp').textContent='▶ Reprendre'}};
$('bs').onclick=()=>{idx=file.length; speechSynthesis.cancel(); $('bp').textContent='⏸ Pause';};
function voix(){const n=speechSynthesis.getVoices().filter(v=>v.lang.toLowerCase().startsWith('fr')).length;
  $('vinfo').textContent=n?`(${n} voix française(s) détectée(s))`:'(aucune voix française détectée dans ce navigateur)';}
speechSynthesis.onvoiceschanged=voix; voix();
$('bm').onclick=async()=>{                           // fabrique le MP3 sur le serveur (Piper, local)
  $('dmp3').hidden=true; $('bm').disabled=true; $('minfo').textContent='Démarrage…';
  const r=await fetch('/api/mp3',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({lignes,id:idVideo})});
  const j=await r.json(); if(!r.ok){$('minfo').textContent='Erreur : '+j.erreur;$('bm').disabled=false;return}
  const t=setInterval(async()=>{
    const s=await (await fetch('/api/etat/'+j.id)).json();
    if(s.erreur){clearInterval(t);$('minfo').textContent='Erreur : '+s.erreur;$('bm').disabled=false;return}
    if(s.total) $('minfo').textContent=`Synthèse : ${s.fait}/${s.total} phrases`;
    if(s.fini){clearInterval(t);$('minfo').textContent='MP3 prêt.';$('bm').disabled=false;
      $('dmp3').href='/api/mp3/'+j.id;$('dmp3').hidden=false;}
  },1000);};
let confirmeBudget=false;  // passe à vrai seulement après clic sur « Continuer quand même »
const COUL={vert:'#2e7d32',orange:'#ef6c00',rouge:'#c62828'};
async function jauge(){  // barre permanente : estimation locale
  const j=await (await fetch('/api/jauge')).json();
  $('jrempli').style.width=Math.min(100,j.pct)+'%'; $('jrempli').style.background=COUL[j.couleur];
  $('jtxt').textContent=j.depense_eur.toFixed(2)+' € dépensés / '+j.budget_eur+' € · '+j.pct.toFixed(1)+' % · '+j.libelle+(j.avertissement?' · '+j.avertissement:'');
}
$('jrec').onclick=()=>{$('jform').hidden=!$('jform').hidden};
$('jok').onclick=async()=>{
  const m=parseFloat($('jmont').value); if(!(m>=0)){return}
  const r=await fetch('/api/jauge/recalibrer',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({console_usd:m})});
  if(r.ok){$('jform').hidden=true;$('jmont').value='';jauge()}else{$('jtxt').textContent=(await r.json()).erreur}
};
let repriseBudget=()=>$('f').requestSubmit();  // action à relancer après « Continuer quand même »
$('jgo').onclick=()=>{confirmeBudget=true;$('jconf').hidden=true;repriseBudget()};
jauge();
$('bf').onclick=async()=>{  // fiche : UN appel payant ; le bouton est bloqué tant que la tâche tourne
  repriseBudget=()=>$('bf').click();
  $('trans').hidden=true; $('res').hidden=true; $('fich').hidden=true; $('msg').className=''; $('p').hidden=true;
  $('msg').textContent='Démarrage de la fiche…'; $('bf').disabled=true;
  const r=await fetch('/fiche',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:$('url').value,confirme:confirmeBudget})});
  confirmeBudget=false; $('jconf').hidden=true;
  const j=await r.json();
  if(!r.ok){
    $('bf').disabled=false;
    if(j.confirmation_requise){$('msg').textContent='';$('jconft').textContent=j.erreur;$('jconf').hidden=false;return}
    fin(j.erreur);return}
  const t=setInterval(async()=>{
    const s=await (await fetch('/api/etat/'+j.id)).json();
    jauge();
    if(s.erreur){clearInterval(t);$('bf').disabled=false;fin(s.erreur);return}
    if(s.phase&&!s.fini){$('msg').textContent=s.phase}
    if(s.fini){clearInterval(t);$('bf').disabled=false;$('msg').textContent='Fiche terminée (généré, non vérifié).';
      $('finfo').textContent=(s.titre||'')+' · fichiers : '+Object.values(s.fichiers).filter(x=>x).join(' · ');
      $('favert').textContent=(s.avertissements||[]).join(' ; ');
      $('ftexte').textContent=s.fiche_md; $('fich').hidden=false;}  // textContent : jamais de HTML injecté
  },2000);
};
$('bt').onclick=async()=>{  // transcription gratuite : aucun appel à l'API Anthropic
  $('trans').hidden=true; $('res').hidden=true; $('msg').className=''; $('msg').textContent='Transcription en cours…';
  const r=await fetch('/transcribe',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:$('url').value})});
  const j=await r.json(); if(!r.ok){fin(j.erreur);return}
  $('msg').textContent='';
  $('tinfo').textContent=j.nb+' segments · '+j.duree+' · sous-titres '+j.sous_titres+' · '+(j.fichier?('enregistré : '+j.fichier):('non enregistré : '+j.avertissement));
  $('ttexte').textContent=j.segments.map(s=>'['+s.t+'] '+s.texte).join('\n');  // textContent : jamais de HTML injecté
  $('trans').hidden=false;
};
$('bkm').onclick=e=>{  // ce lien se GLISSE dans les favoris ; cliqué ici, il enverrait la page du traducteur elle-même
  e.preventDefault(); $('trans').hidden=true; $('msg').className='';
  $('msg').textContent="Ce lien se glisse dans la barre de favoris (clic maintenu, puis déposer). Ensuite, clique-le depuis l'onglet d'une vidéo YouTube, pas ici.";
};
const lienUrl=new URLSearchParams(location.search).get('url');  // venu du marque-page
if(lienUrl){
  if(/youtu|^[A-Za-z0-9_-]{11}$/.test(lienUrl)){$('url').value=lienUrl; $('bt').click();}  // pré-remplit et lance la transcription (gratuite)
  else{  // adresse reçue qui n'est pas une vidéo YouTube : message clair, rien n'est lancé
    history.replaceState(null,'','/'); $('msg').className='err';
    $('msg').textContent="L'adresse reçue n'est pas une vidéo YouTube. Clique le marque-page depuis l'onglet de la vidéo.";
  }
}
function fin(m){$('p').hidden=true;$('msg').className='err';$('msg').textContent='Erreur : '+m}
</script></body></html>"""


def lire_limite(valeur):
    """Limite de segments (essai bon marché) : vide ou absente = pas de limite ; ValueError si invalide."""
    if valeur is None or str(valeur).strip() == "":
        return None  # vidéo entière
    n = int(str(valeur).strip())  # ValueError si ce n'est pas un entier
    if n < 1:
        raise ValueError("La limite de segments doit être un entier ≥ 1.")
    return n


def travailler(tid, video_id, limite=None, confirme=False):
    """Exécute la traduction dans un thread et met à jour l'état de la tâche."""
    etat = TACHES[tid]  # état partagé avec le navigateur
    try:
        segments = tv.recuperer_segments(video_id)  # sous-titres anglais
        if limite:
            segments = segments[:limite]  # essai : seulement les N premiers segments (moins d'appels API)
        etat.update(total=len(segments), fait=0)
        client = anthropic.Anthropic()  # lit ANTHROPIC_API_KEY
        trad = tv.traduire_segments(client, segments, lambda f, t: etat.update(fait=f),
                                    usage=jauge.enregistrer_usage,  # coût de chaque appel -> cumul
                                    avant_appel=lambda: jauge.verifier(confirme))  # stoppe AVANT un appel au-delà de 100 %
        srt, md, manq = tv.construire_sorties(video_id, segments, trad)
        etat.update(srt=srt, md=md, manquants=manq, fini=True)
    except Exception as e:  # message lisible côté page, sans détail interne
        etat["erreur"] = f"{type(e).__name__} : {str(e)[:200]}"


@app.get("/")
def accueil():
    return PAGE  # page unique


@app.post("/api/lancer")
def lancer():
    if not os.environ.get("ANTHROPIC_API_KEY"):  # sans clé, inutile de commencer
        return jsonify(erreur="ANTHROPIC_API_KEY non définie côté serveur."), 500
    donnees = request.get_json(silent=True) or {}  # corps JSON de la page
    try:
        video_id = tv.extraire_id(donnees.get("url", "").strip())
        limite = lire_limite(donnees.get("max"))  # None = vidéo entière
    except ValueError as e:
        return jsonify(erreur=str(e)), 400  # URL ou limite invalide
    confirme = donnees.get("confirme") is True  # confirmation explicite (booléen vrai uniquement)
    try:
        jauge.verifier(confirme)  # à 100 % : aucun appel sans confirmation
    except jauge.BudgetAtteint as e:
        return jsonify(erreur=str(e), confirmation_requise=True), 409
    tid = uuid.uuid4().hex  # identifiant de la tâche
    TACHES[tid] = {"fini": False, "video_id": video_id, "base": noms.base_pour(video_id, dossier_fiches())}
    threading.Thread(target=travailler, args=(tid, video_id, limite, confirme), daemon=True).start()
    return jsonify(id=tid)


@app.get("/api/jauge")
def api_jauge():
    return jsonify(jauge.etat())  # estimation locale, jamais la facture


@app.post("/api/jauge/recalibrer")
def api_recalibrer():
    """Aligne la jauge sur le montant lu dans la Console (US$)."""
    try:
        return jsonify(jauge.recalibrer((request.get_json(silent=True) or {}).get("console_usd")))
    except ValueError as e:
        return jsonify(erreur=str(e)), 400


def dossier_fiches():
    """Fiches FR (.md) : sous md/tools/, jamais /mnt/vault_rag ; surchargeable pour les tests."""
    return os.environ.get("ZETA_SORTIE_FICHES") or os.path.expanduser("~/projet_zeta/md/tools/fiches")


def dossier_fiches_pdf():
    """Fiches PDF : sous pdf/tools/, jamais /mnt/vault_rag."""
    return os.environ.get("ZETA_SORTIE_FICHES_PDF") or os.path.expanduser("~/projet_zeta/pdf/tools/fiches")


def python_pdf():
    """Interpréteur qui possède ReportLab : le venv du projet (zeta_env), pas celui du traducteur."""
    return os.environ.get("ZETA_PDF_PYTHON") or os.path.expanduser("~/projet_zeta/zeta_env/bin/python3")


def fabriquer_pdf(chemin_md):
    """PDF de la fiche (ReportLab, polices DejaVu) via un sous-processus ; renvoie le chemin du PDF."""
    os.makedirs(dossier_fiches_pdf(), exist_ok=True)
    pdf = os.path.join(dossier_fiches_pdf(), os.path.basename(chemin_md)[:-3] + ".pdf")
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fiche_pdf.py")
    r = subprocess.run([python_pdf(), "-I", script, chemin_md, pdf], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(f"code {r.returncode}")
    return pdf


FICHES_EN_COURS = set()  # vidéos dont la fiche est en cours : jamais deux appels pour la même vidéo à la fois
VERROU_FICHES = threading.Lock()


def fabriquer_fiche(tid, video_id):
    """Tâche de fond : sous-titres (gratuit) -> UN appel API -> fiche .md + texte source .md + PDF."""
    etat = TACHES[tid]
    try:
        etat["phase"] = "Sous-titres (gratuit)…"
        info = tv.recuperer_transcription(video_id)
        fiche.verifier_taille(fiche.construire_message(info))  # trop long : refus AVANT tout appel
        jour = datetime.date.today()  # même date pour tous les fichiers de la vidéo
        chemin_en = tv.ecrire_transcription_md(info, dossier_transcriptions(), jour)  # texte source (nom provisoire : le titre n'existe pas encore)
        etat["phase"] = "Appel API (un seul) : rédaction de la fiche…"
        client = anthropic.Anthropic(max_retries=0, timeout=300)  # JAMAIS de relance automatique : un seul appel
        sortie, tronque = fiche.generer(client, info, usage=jauge.enregistrer_usage)
        titre, corps = fiche.analyser(sortie)
        chemin_fr = fiche.ecrire_fiche_md(info, titre, corps, dossier_fiches(), fiche.config()["modele"], jour, tronque)
        base = os.path.basename(chemin_fr)[: -len("_fr.md")]  # nom de base commun : AAAAMMJJ_<id>_<titre-court>
        if noms.slug(titre):  # titre connu : le texte source reprend la même base (l'ancien nom provisoire est retiré)
            nouveau_en = tv.ecrire_transcription_md(info, dossier_transcriptions(), jour, base)
            if nouveau_en != chemin_en and os.path.exists(chemin_en):
                os.unlink(chemin_en)
            chemin_en = nouveau_en
        avertissements = []
        if tronque:  # plafond atteint : le contenu s'arrête en plein milieu, ne pas s'y fier
            avertissements.append(f"RÉPONSE TRONQUÉE (plafond de {fiche.config()['max_tokens']} jetons de sortie atteint) : fiche INCOMPLÈTE")
        manquantes = fiche.sections_manquantes(corps)
        if manquantes:
            avertissements.append("Plan non respecté, sections absentes : " + ", ".join(manquantes))
        if not titre:
            avertissements.append("Titre absent de la réponse : à renommer")
        chemin_pdf = None
        try:
            chemin_pdf = fabriquer_pdf(chemin_fr)
        except Exception as e:  # le .md est déjà écrit : on le garde
            avertissements.append(f"PDF non créé ({type(e).__name__})")
        with open(chemin_fr, encoding="utf-8") as f:
            texte_fiche = f.read()
        etat.update(fini=True, titre=titre, fiche_md=texte_fiche, avertissements=avertissements,
                    fichiers={"source_en": os.path.basename(chemin_en), "fiche_fr": os.path.basename(chemin_fr),
                              "pdf": os.path.basename(chemin_pdf) if chemin_pdf else None})
    except (tv.SansSousTitres, tv.TranscriptionImpossible, fiche.TropLong) as e:
        etat["erreur"] = str(e)  # message déjà lisible
    except Exception as e:  # message lisible côté page, sans détail interne
        etat["erreur"] = f"{type(e).__name__} : {str(e)[:200]}"
    finally:
        with VERROU_FICHES:
            FICHES_EN_COURS.discard(video_id)


@app.post("/fiche")
def lancer_fiche():
    """Fiche de cours : UN appel payant par vidéo. Refuse si budget atteint (sans confirmation) ou si déjà en cours."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return jsonify(erreur="ANTHROPIC_API_KEY non définie côté serveur."), 500
    donnees = request.get_json(silent=True) or {}
    try:
        video_id = tv.extraire_id(str(donnees.get("url", "")).strip())
    except ValueError as e:
        return jsonify(erreur=str(e)), 400
    try:
        jauge.verifier(donnees.get("confirme") is True)  # à 100 % : confirmation explicite requise
    except jauge.BudgetAtteint as e:
        return jsonify(erreur=str(e), confirmation_requise=True), 409
    with VERROU_FICHES:
        if video_id in FICHES_EN_COURS:
            return jsonify(erreur="Une fiche est déjà en cours pour cette vidéo : aucun second appel n'a été lancé."), 409
        FICHES_EN_COURS.add(video_id)
    tid = uuid.uuid4().hex
    TACHES[tid] = {"fini": False}
    threading.Thread(target=fabriquer_fiche, args=(tid, video_id), daemon=True).start()
    return jsonify(id=tid)


def dossier_transcriptions():
    """Dossier de sortie des textes sources (jamais /mnt/vault_rag) ; surchargeable pour les tests."""
    return os.environ.get("ZETA_SORTIE_TRANSCRIPTIONS") or os.path.expanduser("~/projet_zeta/md/tools/transcriptions")


@app.post("/transcribe")
def transcrire():
    """Transcription GRATUITE : sous-titres anglais -> segments + .md. N'utilise jamais la clé API."""
    donnees = request.get_json(silent=True) or {}
    try:
        video_id = tv.extraire_id(str(donnees.get("url", "")).strip())
    except ValueError as e:
        return jsonify(erreur=str(e)), 400  # lien invalide
    try:
        info = tv.recuperer_transcription(video_id)
    except tv.SansSousTitres as e:
        return jsonify(erreur=str(e)), 404  # aucune piste de sous-titres
    except tv.TranscriptionImpossible as e:
        return jsonify(erreur=str(e)), 502  # blocage YouTube, réseau, vidéo indisponible
    reponse = {
        "id": video_id, "nb": len(info["segments"]), "duree": info["duree"],
        "sous_titres": "automatiques" if info["automatique"] else "manuels",
        "segments": [{"t": tv.formater_duree(d), "texte": t} for d, _dur, t in info["segments"]],
        "texte": " ".join(t for _d, _dur, t in info["segments"]),  # texte brut
    }
    try:
        base = noms.base_pour(video_id, dossier_fiches())  # base de la fiche si elle existe, sinon AAAAMMJJ_<id>
        reponse["fichier"] = os.path.basename(tv.ecrire_transcription_md(info, dossier_transcriptions(), None, base))
    except OSError as e:  # on renvoie quand même le texte
        reponse["fichier"], reponse["avertissement"] = None, f"écriture impossible ({type(e).__name__})"
    return jsonify(reponse)


def fabriquer_mp3(tid, lignes):
    """Génère le MP3 dans un thread ; l'état suit la progression."""
    etat = TACHES[tid]
    try:
        etat["mp3"] = am.lignes_vers_mp3(lignes, lambda f, t: etat.update(fait=f, total=t))
        etat["fini"] = True
    except Exception as e:  # message lisible côté page
        etat["erreur"] = f"{type(e).__name__} : {str(e)[:200]}"


@app.post("/api/mp3")
def lancer_mp3():
    lignes = (request.get_json(silent=True) or {}).get("lignes")  # lignes françaises envoyées par la page
    if not isinstance(lignes, list) or not all(isinstance(l, str) for l in lignes) or not lignes:
        return jsonify(erreur="Aucun texte à lire."), 400
    tid = uuid.uuid4().hex
    base = None
    vid = (request.get_json(silent=True) or {}).get("id")
    if isinstance(vid, str) and re.fullmatch(noms.ID_VIDEO, vid):  # id valide seulement : sinon nom générique
        base = noms.base_pour(vid, dossier_fiches())
    TACHES[tid] = {"fini": False, "base": base}
    threading.Thread(target=fabriquer_mp3, args=(tid, lignes), daemon=True).start()
    return jsonify(id=tid)


@app.get("/api/mp3/<tid>")
def telecharger_mp3(tid):
    mp3 = TACHES.get(tid, {}).get("mp3")  # octets du MP3 si prêt
    base = TACHES.get(tid, {}).get("base")  # AAAAMMJJ_<id>[_<titre-court>] ou None (texte chargé depuis un fichier)
    if not mp3:
        return jsonify(erreur="MP3 non prêt ou inconnu"), 404
    return send_file(io.BytesIO(mp3), mimetype="audio/mpeg", as_attachment=True,
                     download_name=(base + "_fr.mp3") if base else "traduction_fr.mp3")


@app.get("/api/etat/<tid>")
def etat_sans_donnees(tid):
    """État léger : n'envoie jamais les octets du MP3 dans le JSON."""
    e = TACHES.get(tid, {"erreur": "tâche inconnue"})
    return jsonify({k: v for k, v in e.items() if k != "mp3"})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)  # local uniquement : la clé API ne doit pas être exposée
