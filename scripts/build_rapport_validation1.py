"""Generate a concise progress report for Sanad AI Validation 1."""

from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "output" / "pdf" / "Rapport_travail_Sanad_AI_Validation1.pdf"
DEST.parent.mkdir(parents=True, exist_ok=True)

FONT_DIR = Path("C:/Windows/Fonts")
pdfmetrics.registerFont(TTFont("Arial", str(FONT_DIR / "arial.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Bold", str(FONT_DIR / "arialbd.ttf")))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold")

NAVY = colors.HexColor("#16364B")
TEAL = colors.HexColor("#087F8C")
INK = colors.HexColor("#233642")
MUTED = colors.HexColor("#536875")
PALE = colors.HexColor("#EAF3F3")

styles = {
    "title": ParagraphStyle("title", fontName="Arial-Bold", fontSize=20, leading=25, textColor=NAVY, spaceAfter=8),
    "subtitle": ParagraphStyle("subtitle", fontName="Arial", fontSize=10, leading=14, textColor=MUTED, spaceAfter=10),
    "h2": ParagraphStyle("h2", fontName="Arial-Bold", fontSize=11.5, leading=14, textColor=TEAL, spaceBefore=9, spaceAfter=4),
    "body": ParagraphStyle("body", fontName="Arial", fontSize=9, leading=12.5, textColor=INK, spaceAfter=5),
    "small": ParagraphStyle("small", fontName="Arial", fontSize=8.1, leading=10, textColor=INK),
    "th": ParagraphStyle("th", fontName="Arial-Bold", fontSize=8.1, leading=10, textColor=colors.white),
}


def p(value, style="body"):
    return Paragraph(value, styles[style])


def footer(canvas, doc):
    canvas.saveState()
    width, _ = A4
    canvas.setStrokeColor(colors.HexColor("#CBD8DD"))
    canvas.line(18 * mm, 17 * mm, width - 18 * mm, 17 * mm)
    canvas.setFont("Arial", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 12 * mm, "Sanad AI  |  Rapport d'avancement, validation 1")
    canvas.drawRightString(width - 18 * mm, 12 * mm, str(doc.page))
    canvas.restoreState()


story = [
    p("Rapport d'avancement — Sanad AI", "title"),
    p("Mini-projet AWD, validation 1  |  ESPRIT 2026–2027  |  4 décembre 2026", "subtitle"),
    HRFlowable(width="100%", thickness=1.2, color=TEAL, spaceAfter=8),
    p("1. Objet et périmètre", "h2"),
    p("Sanad AI coordonne l'accès aux soins et aux ressources médicales en zone de crise. Le projet sépare les responsabilités en microservices possédant chacun leurs données. La grille de validation 1 demande la conception, les projets créés dans le dépôt, la documentation et une présentation. La logique métier complète n'est pas attendue avant la validation de la conception."),
    p("2. Travail réalisé", "h2"),
    p("Cinq projets Spring Boot ont été ajoutés pour Accréditation, Consultation, Dossier médical, Urgences et Notification. Un projet FastAPI a été ajouté pour AI Service. Ressources et Messagerie existaient déjà. Les projets ajoutés exposent une route de statut pour la démonstration."),
]

rows = [
    [p("Microservice", "th"), p("État au 4 décembre", "th")],
    [p("Accréditation", "small"), p("Projet Spring Boot créé ; statut vérifié ; métier à développer.", "small")],
    [p("Consultation", "small"), p("Projet Spring Boot créé ; statut vérifié ; métier à développer.", "small")],
    [p("Dossier médical", "small"), p("Projet Spring Boot créé ; statut vérifié ; métier à développer.", "small")],
    [p("Ressources", "small"), p("Base technique existante ; tests passants ; métier à développer.", "small")],
    [p("Urgences", "small"), p("Projet Spring Boot créé ; statut vérifié ; métier à développer.", "small")],
    [p("AI Service", "small"), p("Projet FastAPI créé ; route de statut vérifiée ; métier à développer.", "small")],
    [p("Notification", "small"), p("Projet Spring Boot créé ; statut vérifié ; responsable à désigner.", "small")],
    [p("Messagerie", "small"), p("Première logique métier déjà présente ; tests passants.", "small")],
]
table = Table(rows, colWidths=[42 * mm, 132 * mm], repeatRows=1, hAlign="LEFT")
table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ("TOPPADDING", (0, 0), (-1, -1), 4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ("LINEBELOW", (0, -1), (-1, -1), 0.4, colors.HexColor("#C5D7DC")),
]))
story.extend([
    Spacer(1, 2 * mm),
    table,
    p("3. Documentation et support oral", "h2"),
    p("Le README racine présente le sujet, les acteurs, le découpage, la propriété des données, l'architecture et le lancement. Les contrats REST et RabbitMQ ainsi que les diagrammes UML existaient dans la documentation et ont été utilisés pour aligner les projets. Un support PDF de dix pages et une trame orale répartissent la présentation entre les responsables."),
    p("4. Vérifications effectuées", "h2"),
    p("Les cinq nouveaux services Java compilent et ont répondu à leur route de statut après démarrage. AI Service a démarré sous Uvicorn et a répondu à /api/ai/status. Les tests Maven existants de Ressources et de Messagerie passent. Le PDF de présentation comporte dix pages et a été contrôlé visuellement."),
    p("5. Points à terminer avant la soutenance", "h2"),
    p("Chaque membre doit présenter son propre microservice et publier de vrais commits avec son compte. L'équipe doit désigner le responsable de Notification, vérifier que le dépôt GitHub est public et accessible, puis déposer sur Blackboard son lien, le nom du projet et les membres. Une répétition chronométrée reste nécessaire pour tenir les dix minutes."),
    p("6. Suite après la validation", "h2"),
    p("Après validation de la conception, l'équipe pourra développer les règles métier, les bases privées et les échanges entre services, puis créer le Gateway, Eureka, le Config Server et le client Angular. Le présent rapport décrit la préparation de la validation 1 ; il ne constitue pas une attestation de système complet en production."),
])

doc = SimpleDocTemplate(
    str(DEST), pagesize=A4,
    rightMargin=18 * mm, leftMargin=18 * mm,
    topMargin=17 * mm, bottomMargin=21 * mm,
    title="Rapport d'avancement Sanad AI - Validation 1",
    author="Sanad AI",
)
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(DEST)
