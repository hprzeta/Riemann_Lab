#!/usr/bin/env python3
"""Interface web : colle une URL YouTube anglaise, obtiens la traduction française.

Lancement : ANTHROPIC_API_KEY=*** ./venv/bin/python app.py  puis http://127.0.0.1:5000
"""
import os  # clé API
import threading  # traduction en tâche de fond
import uuid  # identifiants de tâches

import io  # MP3 en mémoire

import anthropic  # SDK Claude
from flask import Flask, jsonify, request, send_file  # micro-serveur web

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
</style></head><body>
<h1>Traducteur de vidéo YouTube : anglais → français</h1>
<form id="f"><input id="url" placeholder="https://www.youtube.com/watch?v=…" required>
<button>Traduire</button></form>
<progress id="p" value="0" max="100" hidden></progress>
<p id="msg"></p>
<p>Ou charger une traduction déjà téléchargée (.md ou .srt) : <input type="file" id="fic" accept=".md,.srt,.txt"></p>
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
  e.preventDefault(); $('res').hidden=true; $('msg').className=''; $('msg').textContent='Démarrage…'; $('p').hidden=false; $('p').value=0;
  const r=await fetch('/api/lancer',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:$('url').value})});
  const j=await r.json(); if(!r.ok){fin(j.erreur);return}
  const t=setInterval(async()=>{
    const s=await (await fetch('/api/etat/'+j.id)).json();
    if(s.erreur){clearInterval(t);fin(s.erreur);return}
    if(s.total){$('p').value=100*s.fait/s.total;$('msg').textContent=`Traduction : ${s.fait}/${s.total} segments`}
    if(s.fini){clearInterval(t);$('p').hidden=true;
      $('msg').textContent=s.manquants?`Terminé (${s.manquants} segment(s) laissé(s) en anglais).`:'Terminé.';
      afficher(s.md);
      $('dsrt').href=URL.createObjectURL(new Blob([s.srt],{type:'text/plain'}));
      $('dmd').href=URL.createObjectURL(new Blob([s.md],{type:'text/markdown'}));}
  },1500);
};
let lignes=[], file=[], idx=0;                       // lignes françaises, file de lecture, position
function afficher(md){                               // affiche le texte et mémorise les lignes à lire
  lignes=md.split('\n').map(l=>l.replace(/^\*\*\[\d+:\d+\]\*\*\s*/,'').trim()).filter(l=>l&&!l.startsWith('#'));
  $('texte').textContent=md; $('res').hidden=false;}
function depuisSrt(t){                               // extrait le texte d'un .srt (sans numéros ni horodatages)
  return t.split('\n').map(l=>l.trim()).filter(l=>l&&!/^\d+$/.test(l)&&!/-->/.test(l)).join('\n');}
$('fic').onchange=async e=>{                         // charge un fichier déjà téléchargé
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
  const r=await fetch('/api/mp3',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({lignes})});
  const j=await r.json(); if(!r.ok){$('minfo').textContent='Erreur : '+j.erreur;$('bm').disabled=false;return}
  const t=setInterval(async()=>{
    const s=await (await fetch('/api/etat/'+j.id)).json();
    if(s.erreur){clearInterval(t);$('minfo').textContent='Erreur : '+s.erreur;$('bm').disabled=false;return}
    if(s.total) $('minfo').textContent=`Synthèse : ${s.fait}/${s.total} phrases`;
    if(s.fini){clearInterval(t);$('minfo').textContent='MP3 prêt.';$('bm').disabled=false;
      $('dmp3').href='/api/mp3/'+j.id;$('dmp3').hidden=false;}
  },1000);};
function fin(m){$('p').hidden=true;$('msg').className='err';$('msg').textContent='Erreur : '+m}
</script></body></html>"""


def travailler(tid, video_id):
    """Exécute la traduction dans un thread et met à jour l'état de la tâche."""
    etat = TACHES[tid]  # état partagé avec le navigateur
    try:
        segments = tv.recuperer_segments(video_id)  # sous-titres anglais
        etat.update(total=len(segments), fait=0)
        client = anthropic.Anthropic()  # lit ANTHROPIC_API_KEY
        trad = tv.traduire_segments(client, segments, lambda f, t: etat.update(fait=f))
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
    try:
        video_id = tv.extraire_id((request.get_json(silent=True) or {}).get("url", "").strip())
    except ValueError as e:
        return jsonify(erreur=str(e)), 400  # URL invalide
    tid = uuid.uuid4().hex  # identifiant de la tâche
    TACHES[tid] = {"fini": False}
    threading.Thread(target=travailler, args=(tid, video_id), daemon=True).start()
    return jsonify(id=tid)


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
    TACHES[tid] = {"fini": False}
    threading.Thread(target=fabriquer_mp3, args=(tid, lignes), daemon=True).start()
    return jsonify(id=tid)


@app.get("/api/mp3/<tid>")
def telecharger_mp3(tid):
    mp3 = TACHES.get(tid, {}).get("mp3")  # octets du MP3 si prêt
    if not mp3:
        return jsonify(erreur="MP3 non prêt ou inconnu"), 404
    return send_file(io.BytesIO(mp3), mimetype="audio/mpeg", as_attachment=True, download_name="traduction_fr.mp3")


@app.get("/api/etat/<tid>")
def etat_sans_donnees(tid):
    """État léger : n'envoie jamais les octets du MP3 dans le JSON."""
    e = TACHES.get(tid, {"erreur": "tâche inconnue"})
    return jsonify({k: v for k, v in e.items() if k != "mp3"})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)  # local uniquement : la clé API ne doit pas être exposée
