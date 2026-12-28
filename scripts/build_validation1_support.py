"""Build the repository's PDF presentation for the AWD design review."""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph


ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "Documentation" / "Presentation" / "Sanad-AI-Validation1.pdf"
FONT_DIR = Path("C:/Windows/Fonts")
pdfmetrics.registerFont(TTFont("Arial", str(FONT_DIR / "arial.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Bold", str(FONT_DIR / "arialbd.ttf")))

W, H = 960, 540
NAVY = colors.HexColor("#102B3F")
TEAL = colors.HexColor("#087F8C")
PALE = colors.HexColor("#EAF3F3")
INK = colors.HexColor("#22343F")
MUTED = colors.HexColor("#526772")
WHITE = colors.white

c = canvas.Canvas(str(DEST), pagesize=(W, H))
c.setTitle("Sanad AI - Validation 1")


def text(x, top, value, size=20, bold=False, color=INK, width=None, leading=None):
    style = ParagraphStyle(
        "body", fontName="Arial-Bold" if bold else "Arial", fontSize=size,
        leading=leading or size * 1.32, textColor=color,
    )
    p = Paragraph(value, style)
    _, height = p.wrap(width or W - x - 48, H)
    p.drawOn(c, x, H - top - height)
    return height


def page(title, number, subtitle=None):
    c.setFillColor(WHITE)
    c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(NAVY)
    c.rect(0, H - 11, W, 11, fill=1, stroke=0)
    text(45, 35, title, 29, True, NAVY)
    if subtitle:
        text(45, 79, subtitle, 15, False, MUTED)
    c.setStrokeColor(colors.HexColor("#CEDBDD"))
    c.line(45, 36, W - 45, 36)
    text(45, 510, "Sanad AI  |  AWD, validation 1", 10, False, MUTED)
    text(W - 80, 510, f"{number:02d}", 10, True, MUTED)


def section(x, top, title, body, width):
    text(x, top, title, 17, True, TEAL, width)
    text(x, top + 31, body, 17, False, INK, width)


def pill(x, y, label, width):
    c.setFillColor(PALE)
    c.roundRect(x, H - y - 46, width, 46, 11, fill=1, stroke=0)
    text(x + 13, y + 10, label, 16, True, NAVY, width - 26)


def arrow(x1, y1, x2, y2):
    c.setStrokeColor(TEAL)
    c.setFillColor(TEAL)
    c.setLineWidth(2)
    c.line(x1, H - y1, x2, H - y2)
    if x1 == x2:
        direction = 1 if y2 > y1 else -1
        points = [(x2, H-y2), (x2-5, H-y2+direction*9), (x2+5, H-y2+direction*9)]
    else:
        direction = 1 if x2 > x1 else -1
        points = [(x2, H-y2), (x2-direction*9, H-y2-5), (x2-direction*9, H-y2+5)]
    p = c.beginPath()
    p.moveTo(*points[0])
    for pt in points[1:]:
        p.lineTo(*pt)
    p.close()
    c.drawPath(p, fill=1, stroke=0)


def service(number, owner, title, responsibility, database, entities, routes, interaction, fallback):
    page(title, number, owner)
    section(48, 142, "Responsabilité", responsibility, 400)
    section(48, 252, "Données propres", f"<b>{database}</b><br/>{entities}", 400)
    section(490, 142, "API REST prévue", routes, 420)
    section(490, 272, "Interaction", interaction, 420)
    section(490, 383, "Si la cible est indisponible", fallback, 420)
    c.showPage()


# Cover
c.setFillColor(NAVY)
c.rect(0, 0, W, H, fill=1, stroke=0)
c.setFillColor(TEAL)
c.rect(0, 0, 22, H, fill=1, stroke=0)
text(68, 88, "Sanad AI", 53, True, WHITE)
text(68, 173, "Coordonner les soins et les ressources en zone de crise", 25, False, WHITE, 760)
text(68, 330, "Modélisation microservices", 23, True, colors.HexColor("#7DE0DB"))
text(68, 382, "Module AWD, validation 1 · ESPRIT 2026–2027", 17, False, WHITE)
c.showPage()

page("Problème et acteurs", 2, "Une information fiable malgré des services et des ressources dispersés")
section(52, 150, "Problème", "Les structures ne connaissent pas toujours les stocks proches. Les patients et les praticiens ont besoin d'un accès cohérent aux rendez-vous et aux informations autorisées.", 390)
section(500, 150, "Acteurs", "Patients, praticiens, structures de santé, ONG, donateurs, coordinateurs terrain et administrateurs.", 390)
section(52, 326, "Fonctions principales", "Réserver une consultation, vérifier un stock, signaler une urgence et coordonner une intervention.", 840)
c.showPage()

page("Architecture technique", 3, "Chaque service possède sa base et expose ses capacités par API ou événement")
for x, y, label, width in [
    (52, 145, "Angular PWA", 165), (275, 145, "API Gateway", 165),
    (499, 145, "Services Java", 176), (718, 145, "AI FastAPI", 176),
    (52, 255, "Keycloak", 165), (275, 255, "Eureka", 165),
    (499, 255, "Config Server", 176), (718, 255, "RabbitMQ", 176),
]:
    pill(x, y, label, width)
arrow(217, 168, 275, 168)
arrow(440, 168, 499, 168)
arrow(135, 255, 135, 191)
arrow(357, 255, 357, 191)
arrow(587, 255, 587, 191)
arrow(806, 255, 806, 191)
text(340, 320, "Bases privées : PostgreSQL, MongoDB, Redis, MinIO et Qdrant", 14, True, NAVY, 600)
text(52, 365, "REST / OpenFeign", 18, True, TEAL, 390)
text(52, 400, "Une donnée nécessaire immédiatement, avec délai et repli.", 16, width=390)
text(500, 365, "Événements RabbitMQ", 18, True, TEAL, 390)
text(500, 400, "Un fait métier traité ensuite par plusieurs consommateurs.", 16, width=390)
c.showPage()

service(4, "Mohamed Amine Jery", "Accréditation et Habilitation",
        "Vérifier les praticiens et organisations, décider des habilitations et enregistrer les consentements.",
        "PostgreSQL + MinIO", "Dossier, justificatif, décision, habilitation, consentement.",
        "POST /api/accreditation/dossiers<br/>POST /api/accreditation/dossiers/{id}/decisions<br/>GET /api/accreditation/habilitations/me",
        "Publie ProfessionalVerified et ConsentGranted. Notification lit les coordonnées minimales via une API interne.",
        "Notification utilise son cache ou réessaie l'envoi.")
service(5, "Rayen Haddad", "Consultation",
        "Gérer les créneaux, les rendez-vous et la session de consultation.",
        "PostgreSQL", "Créneau, rendez-vous, session, prescription.",
        "POST /api/consultations/slots<br/>POST /api/consultations/appointments<br/>POST /api/consultations/appointments/{id}/session",
        "Lit l'historique autorisé dans Dossier médical et demande un résumé au service IA. Publie AppointmentBooked.",
        "Ouvre la session avec l'historique signalé indisponible.")
service(6, "Chahine Tabbabi", "Dossier médical",
        "Conserver les informations cliniques et tracer chaque accès au dossier.",
        "MongoDB + MinIO", "Dossier, document médical, journal d'accès.",
        "GET /api/records/{patientSub}<br/>GET /api/records/{patientSub}/access-log<br/>GET /internal/records/{patientSub}/history",
        "Fournit un historique filtré à Consultation et un contexte minimal à AI avec consentement. Reçoit PrescriptionIssued.",
        "Les appelants poursuivent sans historique ni contexte médical.")
service(7, "Dhia Ayari", "Ressources et Approvisionnement",
        "Gérer le stock des structures, les campagnes et les dons.",
        "PostgreSQL + Redis", "Structure, médicament, stock, mouvement, campagne, don.",
        "GET /api/resources/medicines<br/>PATCH /api/resources/structures/{id}/stocks/{code}<br/>POST /api/resources/campaigns",
        "Fournit à Urgences les structures proches. Publie StockUpdated et StockCritical vers AI et Urgences.",
        "Urgences utilise son dernier instantané daté des structures.")
service(8, "Firas Khatib", "Urgences et Coordination terrain",
        "Créer les alertes, rechercher les ressources et suivre les interventions.",
        "MongoDB 2dsphere", "Alerte, besoin, intervention, donneur.",
        "POST /api/emergencies/alerts<br/>GET /api/emergencies/alerts/{id}/matches<br/>POST /api/emergencies/alerts/{id}/needs",
        "Demande les structures à Ressources et le groupe sanguin à Dossier médical. Publie ResourceRequested.",
        "Conserve l'alerte, marque le groupe inconnu et affiche le dernier instantané des structures.")
service(9, "Aziz Rajhi", "AI Service et Messagerie",
        "AI propose un triage assisté et des résumés. Messagerie gère les conversations privées.",
        "PostgreSQL + Qdrant ; PostgreSQL", "Triage et prévision ; conversation, message, outbox.",
        "POST /api/ai/triages<br/>POST /internal/ai/summaries<br/>POST /api/messaging/conversations",
        "AI lit un contexte médical minimal consenti. Messagerie publie MessageSent sans contenu privé.",
        "AI analyse sans contexte. L'outbox Messagerie reprend la publication RabbitMQ.")

page("Démonstration et suite", 10, "La validation vérifie la conception et les projets créés")
section(52, 145, "Dans le dépôt", "Backend contient les huit projets. Frontend et Documentation/Presentation et Documentation/Diagrams sont présents. Les contrats décrivent les API et les événements.", 400)
section(500, 145, "Démonstration", "Afficher une route /status, le diagramme d'architecture, l'historique Git et le tableau de suivi des tâches.", 390)
section(52, 330, "Après la validation", "Développer les règles métier, les intégrations, le Gateway, Eureka, Config Server et le client Angular.", 840)
c.showPage()

c.save()
print(DEST)
