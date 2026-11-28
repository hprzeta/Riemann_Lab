#!/usr/bin/env python3
"""Markdown de fiche -> PDF (ReportLab, polices DejaVu). En-tête et pied de page datés, auteur hprzeta.

Usage : ~/projet_zeta/zeta_env/bin/python3 -I fiche_pdf.py fiche_fr.md fiche.pdf
(Exécuté par le venv du PROJET zeta_env : ReportLab n'est pas installé dans le venv du traducteur.)

LIMITE CONNUE : les formules KaTeX ($...$) ne sont pas typographiées ; elles apparaissent en texte brut
monospace (le source LaTeX), lisible mais pas mathématique. Le .md reste la référence.
"""
import datetime  # date de l'en-tête (repli)
import re  # analyse du Markdown
import sys  # arguments
from xml.sax.saxutils import escape  # échappement XML des paragraphes ReportLab

from reportlab.lib import colors  # couleurs
from reportlab.lib.enums import TA_LEFT  # alignement
from reportlab.lib.pagesizes import A4  # format de page
from reportlab.lib.styles import ParagraphStyle  # styles de texte
from reportlab.lib.units import mm  # millimètres
from reportlab.pdfbase import pdfmetrics  # enregistrement des polices
from reportlab.pdfbase.ttfonts import TTFont  # polices TrueType
from reportlab.pdfgen import canvas  # numérotation « page X/Y »
from reportlab.platypus import HRFlowable, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle

POLICES = "/usr/share/fonts/truetype/dejavu/"
for nom, fichier in (("DejaVu", "DejaVuSans.ttf"), ("DejaVu-Bold", "DejaVuSans-Bold.ttf"),
                     ("DejaVu-Oblique", "DejaVuSans-Oblique.ttf"), ("DejaVuMono", "DejaVuSansMono.ttf"),
                     ("DejaVuMono-Bold", "DejaVuSansMono-Bold.ttf")):
    pdfmetrics.registerFont(TTFont(nom, POLICES + fichier))
pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold", italic="DejaVu-Oblique", boldItalic="DejaVu-Bold")

BASE = ParagraphStyle("base", fontName="DejaVu", fontSize=9.5, leading=13.5, alignment=TA_LEFT, spaceAfter=4)
H1 = ParagraphStyle("h1", parent=BASE, fontName="DejaVu-Bold", fontSize=16, leading=20, spaceBefore=6, spaceAfter=8)
H2 = ParagraphStyle("h2", parent=BASE, fontName="DejaVu-Bold", fontSize=12.5, leading=16, spaceBefore=10, spaceAfter=5)
H3 = ParagraphStyle("h3", parent=BASE, fontName="DejaVu-Bold", fontSize=10.5, leading=14, spaceBefore=6, spaceAfter=3)
CITATION = ParagraphStyle("cit", parent=BASE, leftIndent=10, textColor=colors.HexColor("#444444"), fontName="DejaVu-Oblique")
PUCE = ParagraphStyle("puce", parent=BASE, leftIndent=14, bulletIndent=2, spaceAfter=2)
CELLULE = ParagraphStyle("cel", parent=BASE, fontSize=8.3, leading=10.6, spaceAfter=0)
META = ParagraphStyle("meta", parent=BASE, fontName="DejaVuMono", fontSize=7.8, leading=10.2, textColor=colors.HexColor("#333333"))
CODE = ParagraphStyle("code", fontName="DejaVuMono", fontSize=8, leading=10.5, backColor=colors.HexColor("#f3f3f3"),
                      borderPadding=3, spaceAfter=6, leftIndent=4)


def inline(t: str) -> str:
    """Markdown en ligne -> balises ReportLab ; formules et code en monospace (source brut)."""
    t = re.sub(r"[\U0001F000-\U0001FFFF]", "", t)  # pas d'émojis : DejaVu n'a pas ces glyphes
    garde = []  # segments protégés (formules, code)

    def proteger(m):
        garde.append(m.group(0))
        return f"\x00{len(garde) - 1}\x00"
    t = re.sub(r"\$\$.+?\$\$|\$[^$\n]+?\$|`[^`\n]+`", proteger, t)
    t = escape(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)

    def restituer(m):
        brut = garde[int(m.group(1))]
        if brut.startswith("`"):
            brut = brut[1:-1]
        return f'<font name="DejaVuMono" size="8.6">{escape(brut)}</font>'
    return re.sub(r"\x00(\d+)\x00", restituer, t)


def lire_meta(lignes):
    """Frontmatter YAML simple -> (dict, index de la première ligne du corps)."""
    if not lignes or lignes[0].strip() != "---":
        return {}, 0
    meta = {}
    for i in range(1, len(lignes)):
        if lignes[i].strip() == "---":
            return meta, i + 1
        if ":" in lignes[i]:
            k, v = lignes[i].split(":", 1)
            meta[k.strip()] = v.strip().strip('"')
    return {}, 0


def construire(lignes, meta):
    """Liste de « flowables » ReportLab à partir des lignes du corps."""
    f, para = [], []

    def vider():
        if para:
            f.append(Paragraph(inline(" ".join(para)), BASE))
            para.clear()
    i = 0
    while i < len(lignes):
        l = lignes[i]
        s = l.strip()
        if not s:
            vider()
        elif re.match(r"^#{1,4}\s", s):
            vider()
            n = len(s) - len(s.lstrip("#"))
            f.append(Paragraph(inline(s[n:].strip()), {1: H1, 2: H2}.get(n, H3)))
        elif re.fullmatch(r"-{3,}", s):
            vider()
            f.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#bbbbbb"), spaceBefore=4, spaceAfter=4))
        elif s.startswith("```"):
            vider()
            bloc, i = [], i + 1
            while i < len(lignes) and not lignes[i].strip().startswith("```"):
                bloc.append(lignes[i])
                i += 1
            f.append(Preformatted("\n".join(bloc), CODE))
        elif s.startswith("$$"):
            vider()
            bloc = [s]
            if not (s.endswith("$$") and len(s) > 3):
                i += 1
                while i < len(lignes):
                    bloc.append(lignes[i].strip())
                    if lignes[i].strip().endswith("$$"):
                        break
                    i += 1
            f.append(Preformatted("\n".join(bloc).replace("$$", "").strip(), CODE))
        elif s.startswith("|") and i + 1 < len(lignes) and re.match(r"^\|?[\s:|-]+\|[\s:|-]*$", lignes[i + 1].strip()):
            vider()
            rangs = [s]
            i += 2
            while i < len(lignes) and lignes[i].strip().startswith("|"):
                rangs.append(lignes[i].strip())
                i += 1
            i -= 1
            cases = [[c.strip() for c in r.strip("|").split("|")] for r in rangs]
            nc = max(len(r) for r in cases)
            donnees = [[Paragraph(inline(c), CELLULE) for c in r + [""] * (nc - len(r))] for r in cases]
            largeur = A4[0] - 36 * mm
            t = Table(donnees, colWidths=[largeur / nc] * nc, repeatRows=1)
            t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#999999")),
                                   ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8e8e8")),
                                   ("VALIGN", (0, 0), (-1, -1), "TOP")]))
            f.append(t)
            f.append(Spacer(1, 5))
        elif s.startswith(">"):
            vider()
            f.append(Paragraph(inline(s.lstrip("> ").strip()), CITATION))
        elif re.match(r"^[-*•]\s+", s):
            vider()
            f.append(Paragraph(inline(re.sub(r"^[-*•]\s+", "", s)), PUCE, bulletText="•"))
        elif re.match(r"^\d+[.)]\s+", s):
            vider()
            num = re.match(r"^(\d+)[.)]\s+", s).group(1)
            f.append(Paragraph(inline(re.sub(r"^\d+[.)]\s+", "", s)), PUCE, bulletText=num + "."))
        else:
            para.append(s)
        i += 1
    vider()
    return f


def tronquer(texte: str, police: str, taille: float, largeur: float) -> str:
    """Coupe le texte pour qu'il tienne dans `largeur` (points) et ajoute « … » s'il a été raccourci."""
    if pdfmetrics.stringWidth(texte, police, taille) <= largeur:
        return texte
    while texte and pdfmetrics.stringWidth(texte + "…", police, taille) > largeur:
        texte = texte[:-1]
    return texte.rstrip() + "…"


class CanvasNumerote(canvas.Canvas):
    """Canvas qui écrit en-tête et pied de page datés, avec « page X/Y »."""
    titre, date = "", ""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._pages = []

    def showPage(self):
        self._pages.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._pages)
        for etat in self._pages:
            self.__dict__.update(etat)
            self.setFont("DejaVu", 8)
            self.setFillColor(colors.HexColor("#555555"))
            entete = self.titre if self.titre.lower().startswith("fiche") else "Fiche de cours — " + self.titre  # pas de doublon
            place = A4[0] - 36 * mm - pdfmetrics.stringWidth(self.date, "DejaVu", 8) - 6 * mm  # largeur laissée à la date
            self.drawString(18 * mm, A4[1] - 11 * mm, tronquer(entete, "DejaVu", 8, place))
            self.drawRightString(A4[0] - 18 * mm, A4[1] - 11 * mm, self.date)
            self.line(18 * mm, A4[1] - 13 * mm, A4[0] - 18 * mm, A4[1] - 13 * mm)
            self.drawString(18 * mm, 10 * mm, f"Auteur : hprzeta · généré, non vérifié · {self.date}")
            self.drawRightString(A4[0] - 18 * mm, 10 * mm, f"page {self._pageNumber}/{total}")
            super().showPage()
        super().save()


def convertir(chemin_md: str, chemin_pdf: str) -> None:
    lignes = open(chemin_md, encoding="utf-8").read().split("\n")
    meta, debut = lire_meta(lignes)
    titre = meta.get("titre") or meta.get("title") or "Fiche"
    date = meta.get("date_generation") or datetime.date.today().isoformat()
    CanvasNumerote.titre, CanvasNumerote.date = titre, date
    elements = [Paragraph(inline(titre), H1)]
    for cle in ("id", "source_url", "source_sous_titres", "modele", "statut", "reponse_tronquee", "date_generation"):  # encadré d'identité
        if meta.get(cle):
            elements.append(Paragraph(escape(f"{cle} : {meta[cle]}"), META))
    elements.append(Spacer(1, 6))
    elements += construire(lignes[debut:], meta)
    doc = SimpleDocTemplate(chemin_pdf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=20 * mm,
                            bottomMargin=18 * mm, title=titre, author="hprzeta")
    doc.build(elements, canvasmaker=CanvasNumerote)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage : fiche_pdf.py fiche_fr.md fiche.pdf")
    convertir(sys.argv[1], sys.argv[2])
    print("PDF écrit :", sys.argv[2])
