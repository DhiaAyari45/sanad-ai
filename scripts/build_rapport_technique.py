"""Génère le rapport technique PDF de Sanad AI : architecture, logique de fonctionnement, sécurité, exploitation.

Usage : python scripts/build_rapport_technique.py  ->  output/pdf/Sanad-AI-Rapport-Technique.pdf
"""

from datetime import date
from pathlib import Path

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output" / "pdf" / "Sanad-AI-Rapport-Technique.pdf"

# Arial couvre les accents, l'apostrophe typographique et les flèches.
FONTS = Path("C:/Windows/Fonts")
pdfmetrics.registerFont(TTFont("Body", str(FONTS / "arial.ttf")))
pdfmetrics.registerFont(TTFont("Body-Bold", str(FONTS / "arialbd.ttf")))
pdfmetrics.registerFont(TTFont("Body-Italic", str(FONTS / "ariali.ttf")))
pdfmetrics.registerFont(TTFont("Mono", str(FONTS / "consola.ttf")))
pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold", italic="Body-Italic", boldItalic="Body-Bold")

TEAL = colors.HexColor("#087c70")
TEAL_DARK = colors.HexColor("#075d55")
MINT = colors.HexColor("#e8f3ee")
INK = colors.HexColor("#173236")
GREY = colors.HexColor("#607573")
LINE = colors.HexColor("#cbd8d2")
AMBER = colors.HexColor("#fff4dc")
AMBER_LINE = colors.HexColor("#e3b35b")

base = getSampleStyleSheet()
S = {
    "title": ParagraphStyle("title", parent=base["Title"], fontName="Body-Bold", fontSize=26, leading=32,
                            textColor=INK, alignment=TA_CENTER, spaceAfter=6),
    "subtitle": ParagraphStyle("subtitle", fontName="Body", fontSize=13, leading=18, textColor=GREY,
                               alignment=TA_CENTER),
    "h1": ParagraphStyle("h1", fontName="Body-Bold", fontSize=17, leading=22, textColor=TEAL_DARK,
                         spaceBefore=6, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName="Body-Bold", fontSize=12.5, leading=16, textColor=INK,
                         spaceBefore=10, spaceAfter=4),
    "body": ParagraphStyle("body", fontName="Body", fontSize=10, leading=14.2, textColor=INK, spaceAfter=5),
    "bullet": ParagraphStyle("bullet", fontName="Body", fontSize=10, leading=14, textColor=INK,
                             leftIndent=14, bulletIndent=3, spaceAfter=2),
    "cell": ParagraphStyle("cell", fontName="Body", fontSize=8.6, leading=11, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="Body-Bold", fontSize=8.6, leading=11, textColor=colors.white),
    "note": ParagraphStyle("note", fontName="Body", fontSize=9.2, leading=13, textColor=INK),
    "code": ParagraphStyle("code", fontName="Mono", fontSize=8.6, leading=11.5, textColor=INK,
                           backColor=colors.HexColor("#f2f6f4"), borderPadding=6, leftIndent=6,
                           rightIndent=6, spaceBefore=4, spaceAfter=8),
    "caption": ParagraphStyle("caption", fontName="Body-Italic", fontSize=8.6, leading=11, textColor=GREY,
                              alignment=TA_CENTER, spaceAfter=8),
}


def p(text, style="body"):
    return Paragraph(text, S[style])


def bullets(items):
    return [Paragraph(item, S["bullet"], bulletText="•") for item in items]


def table(rows, widths, header=True):
    data = [[Paragraph(str(c), S["cellb" if header and i == 0 else "cell"]) for c in row]
            for i, row in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [
        ("GRID", (0, 0), (-1, -1), 0.4, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), TEAL)]
        style += [("BACKGROUND", (0, r), (-1, r), MINT) for r in range(2, len(rows), 2)]
    t.setStyle(TableStyle(style))
    return t


def callout(text, fill=AMBER, border=AMBER_LINE):
    t = Table([[Paragraph(text, S["note"])]], colWidths=[170 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), fill), ("BOX", (0, 0), (-1, -1), 0.8, border),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


# --------------------------------------------------------------------------- schéma d'architecture
def box(d, x, y, w, h, lines, fill=colors.white, stroke=TEAL, bold_first=True, size=7.2):
    d.add(Rect(x, y, w, h, rx=4, ry=4, fillColor=fill, strokeColor=stroke, strokeWidth=0.9))
    n = len(lines)
    top = y + h / 2 + (n - 1) * (size + 1.5) / 2 - size / 3
    for i, text in enumerate(lines):
        d.add(String(x + w / 2, top - i * (size + 1.5), text, textAnchor="middle",
                     fontName="Body-Bold" if (i == 0 and bold_first) else "Body", fontSize=size, fillColor=INK))


def arrow(d, x1, y1, x2, y2, color=GREY, width=0.8, dash=None):
    d.add(Line(x1, y1, x2, y2, strokeColor=color, strokeWidth=width, strokeDashArray=dash))
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    s = 4.2
    d.add(Polygon([x2, y2, x2 - s * math.cos(a - 0.4), y2 - s * math.sin(a - 0.4),
                   x2 - s * math.cos(a + 0.4), y2 - s * math.sin(a + 0.4)], fillColor=color, strokeColor=color))


def label(d, x, y, text, size=6.4, color=GREY, anchor="middle"):
    d.add(String(x, y, text, textAnchor=anchor, fontName="Body-Italic", fontSize=size, fillColor=color))


def architecture_drawing():
    W, H = 495, 400
    d = Drawing(W, H)
    # Utilisateur
    box(d, 197, 370, 100, 24, ["Utilisateur", "navigateur / mobile (PWA)"], fill=MINT)
    # Frontend et Keycloak
    box(d, 60, 312, 150, 34, ["Frontend Angular 21 (PWA)", "localhost:4200", "keycloak-js · routes + guards"])
    box(d, 300, 312, 150, 34, ["Keycloak 26 (realm sanad)", "localhost:8180", "OIDC · PKCE · rôles · comptes"],
        fill=AMBER, stroke=AMBER_LINE)
    arrow(d, 230, 370, 150, 346)
    arrow(d, 210, 333, 300, 333, color=AMBER_LINE)
    label(d, 255, 337, "1. connexion PKCE")
    arrow(d, 300, 322, 210, 322, color=AMBER_LINE)
    label(d, 255, 314, "2. jeton JWT")
    # Gateway
    box(d, 120, 248, 255, 32, ["API Gateway — Spring Cloud Gateway", "localhost:8080 · vérifie le JWT · route /api/**",
                               "refuse tout le reste (dont /internal/**)"], fill=colors.HexColor("#d2e9df"))
    arrow(d, 135, 312, 175, 280)
    label(d, 108, 292, "3. /api/... + Bearer JWT", anchor="end")
    box(d, 400, 262, 88, 22, ["Eureka :8761", "découverte"], size=6.6)
    box(d, 400, 234, 88, 22, ["Config Server :8888", "configuration"], size=6.6)
    arrow(d, 400, 268, 375, 266, dash=[2, 2])
    # Microservices
    services = [("Accréditation", ":8081"), ("Consultation", ":8082"), ("Dossier méd.", ":8083"),
                ("Ressources", ":8084"), ("Urgences", ":8085"), ("Notification", ":8086"),
                ("Messagerie", ":8087"), ("AI Service", ":8000")]
    bw, gap, x0, y = 56, 6.4, 2, 168
    centers = []
    for i, (name, port) in enumerate(services):
        x = x0 + i * (bw + gap)
        box(d, x, y, bw, 36, [name, port, "JWT + rôles"], size=6.5)
        centers.append(x + bw / 2)
        arrow(d, 247.5, 248, x + bw / 2, y + 36, color=LINE, width=0.6)
    label(d, 247.5, 214, "4. chaque service revalide le jeton (signature, émetteur, audience sanad-api) et applique "
                         "rôle, propriété, habilitation, consentement", size=6.2)
    # Appels internes
    d.add(Line(centers[1], 168, centers[1], 160, strokeColor=AMBER_LINE, strokeWidth=0.8))
    d.add(Line(centers[1], 160, centers[2], 160, strokeColor=AMBER_LINE, strokeWidth=0.8))
    arrow(d, centers[2], 160, centers[2], 168, color=AMBER_LINE)
    d.add(Line(centers[2] + 8, 168, centers[2] + 8, 156, strokeColor=AMBER_LINE, strokeWidth=0.8))
    d.add(Line(centers[2] + 8, 156, centers[0], 156, strokeColor=AMBER_LINE, strokeWidth=0.8))
    arrow(d, centers[0], 156, centers[0], 168, color=AMBER_LINE)
    label(d, centers[3] + 10, 155, "/internal/** avec jeton du compte de service sanad-internal", size=6.2,
          color=colors.HexColor("#a06b10"), anchor="start")
    # RabbitMQ
    box(d, 2, 112, 491, 26, ["RabbitMQ — échanges topic sanad.<contexte>",
                             "outbox transactionnelle · livraison au moins une fois · déduplication par eventId"],
        fill=colors.HexColor("#f1ecfb"), stroke=colors.HexColor("#8b6fc9"))
    for i in (1, 3, 4, 6):
        arrow(d, centers[i] - 6, 168, centers[i] - 6, 138, color=colors.HexColor("#8b6fc9"), width=0.7)
    for i in (2, 5, 7):
        arrow(d, centers[i] + 6, 138, centers[i] + 6, 168, color=colors.HexColor("#8b6fc9"), width=0.7)
    label(d, 2, 104, "publient : Consultation, Ressources, Urgences, Messagerie   ·   consomment : Dossier médical, "
                     "Notification, AI Service", size=6.2, anchor="start")
    # Données
    stores = [("PostgreSQL", "Accréd. + MinIO"), ("PostgreSQL", "Consultation"), ("MongoDB", "Dossier méd."),
              ("PostgreSQL", "Ressources+Redis"), ("MongoDB", "Urgences"), ("MongoDB", "Notification"),
              ("PostgreSQL", "Messagerie"), ("PostgreSQL", "IA (+Qdrant)")]
    for i, (db, owner) in enumerate(stores):
        x = x0 + i * (bw + gap)
        box(d, x, 40, bw, 28, [db, owner], fill=colors.HexColor("#f2f6f4"), stroke=LINE, size=6.4)
    label(d, 247.5, 76, "une base privée par service (database per service) — aucun service ne lit la base d'un autre",
          size=6.4)
    box(d, 60, 2, 375, 24, ["Docker Compose (Backend/Infrastructure/compose.dev.yml)",
                            "bases, RabbitMQ, Keycloak, MinIO, Redis, Qdrant — ports liés à 127.0.0.1, secrets dans .env"],
        fill=colors.white, stroke=LINE, size=6.6)
    return d


def flow_drawing(steps, title_color=TEAL):
    """Petit schéma horizontal en étapes numérotées."""
    W, H = 495, 62
    d = Drawing(W, H)
    n = len(steps)
    gap = 12
    w = (W - gap * (n - 1)) / n
    for i, (head, text) in enumerate(steps):
        x = i * (w + gap)
        box(d, x, 6, w, 50, [f"{i + 1}. {head}"] + text, fill=MINT if i % 2 == 0 else colors.white,
            stroke=title_color, size=6.6)
        if i < n - 1:
            arrow(d, x + w, 31, x + w + gap, 31, color=TEAL)
    return d


# --------------------------------------------------------------------------- pages
def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Body", 8)
    canvas.setFillColor(GREY)
    if doc.page > 1:
        canvas.drawString(20 * mm, 287 * mm, "Sanad AI — Rapport technique")
        canvas.drawRightString(190 * mm, 287 * mm, "ESPRIT · AWD 2026–2027")
        canvas.setStrokeColor(LINE)
        canvas.line(20 * mm, 285.5 * mm, 190 * mm, 285.5 * mm)
    canvas.drawCentredString(105 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build():
    story = []
    W = 170 * mm

    # ---- Couverture
    story += [Spacer(1, 55 * mm), p("Sanad AI", "title"),
              p("Plateforme de coordination sanitaire en microservices", "subtitle"), Spacer(1, 6 * mm),
              p("Rapport technique — architecture, logique de fonctionnement, sécurité et exploitation", "subtitle"),
              Spacer(1, 30 * mm)]
    story.append(table([
        ["Projet", "Mini-projet Architecture Web Distribuée (AWD), ESPRIT 2026–2027"],
        ["Équipe", "Mohamed Amine Jery · Rayen Haddad · Chahine Tabbabi · Dhia Ayari · Firas Khatib · Aziz Rajhi"],
        ["Dépôt", "github.com/DhiaAyari45/sanad-ai"],
        ["Date du rapport", date.today().strftime("%d/%m/%Y")],
        ["Périmètre", "Environnement de développement local (Docker Compose + services sur l'hôte)"],
    ], [38 * mm, 132 * mm], header=False))
    story.append(PageBreak())

    # ---- Sommaire
    story.append(p("Sommaire", "h1"))
    for line in ["1. Présentation du projet", "2. Équipe et répartition du travail", "3. Architecture générale",
                 "4. Technologies utilisées", "5. Les microservices", "6. Sécurité (Keycloak, Gateway, services)",
                 "7. Communication entre services", "8. Logique de fonctionnement : les parcours métier",
                 "9. Le frontend Angular", "10. Démarrage et exploitation locale", "11. Tests et vérification",
                 "12. État du projet, limites et travail restant", "Annexe — Ports, comptes de test et commandes"]:
        story.append(p(line))
    story.append(PageBreak())

    # ---- 1. Présentation
    story.append(p("1. Présentation du projet", "h1"))
    story.append(p("Sanad AI est une application de <b>coordination sanitaire</b> qui réunit, sur une même "
                   "plateforme, les acteurs de santé : patients, praticiens, structures de santé (organisations), "
                   "coordinateurs d'urgence et administrateurs. Elle couvre la vérification des professionnels, "
                   "les consultations à distance, le dossier médical avec consentement, la gestion des stocks de "
                   "médicaments et des campagnes de dons, la coordination des urgences, une messagerie privée, "
                   "des notifications et une assistance par intelligence artificielle."))
    story.append(p("L'objectif pédagogique est de mettre en œuvre une <b>architecture distribuée</b> réaliste : "
                   "un microservice par domaine métier, une base de données privée par service, un point d'entrée "
                   "unique (API Gateway), une authentification centralisée (Keycloak / OAuth2 / OpenID Connect) et "
                   "des échanges asynchrones par événements (RabbitMQ)."))
    story.append(p("Les rôles utilisateurs", "h2"))
    story.append(table([
        ["Rôle Keycloak", "Qui", "Ce qu'il fait dans l'application"],
        ["patient", "Patient", "Réserve des rendez-vous, tient son dossier médical, accorde ou retire ses "
                               "consentements, fait des dons, demande un triage IA, reçoit les alertes"],
        ["praticien", "Médecin, infirmier…", "Demande son accréditation, publie des créneaux, mène la consultation, "
                                             "prescrit, consulte l'historique si le patient a consenti"],
        ["organisation", "Hôpital, centre, pharmacie", "Demande son accréditation, gère ses structures, stocks et "
                                                       "campagnes de dons"],
        ["coordinateur", "Coordinateur d'urgence", "Ouvre et suit les alertes, déclare les besoins, affecte des "
                                                   "interventions, cherche des donneurs proches"],
        ["admin", "Administrateur", "Valide les accréditations, gère le catalogue de médicaments, supervise"],
        ["service", "Compte technique", "Réservé aux appels entre microservices (/internal/**)"],
    ], [28 * mm, 38 * mm, 104 * mm]))
    story.append(PageBreak())

    # ---- 2. Équipe
    story.append(p("2. Équipe et répartition du travail", "h1"))
    story.append(p("Chaque membre est responsable d'un domaine métier, donc d'un microservice et de sa base de "
                   "données. Le code est rangé par personne dans <font name='Mono'>Backend/&lt;nom&gt;/</font> ; "
                   "les briques communes sont dans <font name='Mono'>Backend/equipe/</font>."))
    story.append(table([
        ["Responsable", "Microservice", "Port", "Domaine"],
        ["Mohamed Amine Jery", "accreditation-service", "8081",
         "Dossiers d'accréditation, justificatifs chiffrés (MinIO), analyse OCR, décisions, habilitations, consentements"],
        ["Rayen Haddad", "consultation-service", "8082",
         "Créneaux, rendez-vous, session de consultation, chat, prescriptions, historique autorisé"],
        ["Chahine Tabbabi", "medical-record-service", "8083",
         "Dossier médical, contrôle du consentement, journal d'accès, projection des ordonnances"],
        ["Dhia Ayari", "resources-service", "8084",
         "Structures, médicaments, stocks versionnés, disponibilité (cache Redis), campagnes, dons"],
        ["Firas Khatib", "emergency-service", "8085",
         "Alertes, besoins, interventions, donneurs disponibles et appariement géographique"],
        ["Aziz Rajhi", "ai-service (Python) + messaging-service", "8000 / 8087",
         "Triage en revue clinique, prévision de rupture de stock, messagerie privée"],
        ["Équipe", "gateway, config, discovery, notification, frontend", "8080, 8888, 8761, 8086, 4200",
         "Point d'entrée, configuration, découverte, notifications, interface Angular"],
    ], [32 * mm, 38 * mm, 22 * mm, 78 * mm]))
    story.append(PageBreak())

    # ---- 3. Architecture
    story.append(p("3. Architecture générale", "h1"))
    story.append(p("L'application suit une architecture <b>microservices</b>. Le navigateur ne parle qu'à deux "
                   "composants : Keycloak pour se connecter, et l'API Gateway pour toutes les données. Le Gateway "
                   "redirige chaque requête vers le microservice propriétaire du domaine."))
    story.append(architecture_drawing())
    story.append(p("Figure 1 — Vue d'ensemble : flux d'authentification (1–4), appels internes et bus d'événements",
                   "caption"))
    story.append(p("Principes d'architecture", "h2"))
    story += bullets([
        "<b>Un service par domaine métier</b> (découpage issu du modèle UML) : chaque service est déployable et "
        "testable seul.",
        "<b>Une base privée par service</b> (<i>database per service</i>) : PostgreSQL pour les données "
        "relationnelles et transactionnelles, MongoDB pour les documents (dossier médical, alertes géolocalisées, "
        "notifications). Aucun service ne lit la base d'un autre.",
        "<b>Point d'entrée unique</b> : Spring Cloud Gateway, seule porte ouverte vers les API.",
        "<b>Identité centralisée</b> : Keycloak émet des jetons JWT signés ; les services les vérifient sans "
        "appeler Keycloak à chaque requête (clés publiques JWKS).",
        "<b>Synchrone quand il faut une réponse immédiate</b> (vérifier une habilitation, un consentement), "
        "<b>asynchrone par événements</b> pour le reste (notifier, archiver, alimenter l'IA).",
        "<b>Eureka et Config Server</b> fournissent la découverte de services et la configuration centralisée.",
    ])
    story.append(PageBreak())

    # ---- 4. Technologies
    story.append(p("4. Technologies utilisées", "h1"))
    story.append(table([
        ["Couche", "Technologies", "Rôle"],
        ["Frontend", "Angular 21 (composants autonomes, signals), keycloak-js 26, Service Worker (PWA)",
         "Interface web installable, une page par domaine"],
        ["Point d'entrée", "Spring Cloud Gateway (WebFlux), Spring Security OAuth2 Resource Server",
         "Routage /api/**, validation JWT, CORS"],
        ["Microservices Java", "Java 17, Spring Boot 4.1, Spring Security, Spring Data (JDBC/JPA, MongoDB), "
                               "Spring AMQP, Spring Cloud (Eureka client, Config client)", "Logique métier et API REST"],
        ["Service IA", "Python 3, FastAPI, Uvicorn, PyJWT, psycopg 3, pika", "Triage, prévision de rupture"],
        ["Identité", "Keycloak 26 (realm sanad)", "Comptes, rôles, OAuth2 / OpenID Connect"],
        ["Messagerie asynchrone", "RabbitMQ 4 (échanges topic)", "Événements métier entre services"],
        ["Données", "PostgreSQL 17 ×5, MongoDB 8, Redis 7, MinIO, Qdrant",
         "Bases privées, cache, fichiers chiffrés, vecteurs (prévu)"],
        ["Infrastructure", "Docker Compose, PowerShell (start-local.ps1)", "Démarrage local reproductible"],
        ["Tests", "JUnit, Python httpx (e2e), Playwright (navigateur)", "Vérification de bout en bout"],
    ], [32 * mm, 80 * mm, 58 * mm]))
    story.append(PageBreak())

    # ---- 5. Microservices
    story.append(p("5. Les microservices", "h1"))
    story.append(p("Chaque service expose ses routes publiques sous <font name='Mono'>/api/&lt;domaine&gt;/**</font>"
                   " (accessibles via le Gateway) et, si besoin, des routes <font name='Mono'>/internal/**</font> "
                   "réservées aux autres services."))
    svc = [
        ("Accréditation &amp; Habilitation (8081 · PostgreSQL + MinIO)",
         ["Un praticien ou une organisation ouvre un <b>dossier</b> ; l'administrateur rend une <b>décision</b> "
          "(APPROVED / REJECTED) qui crée une <b>habilitation</b> active.",
          "Les <b>justificatifs</b> sont chiffrés (AES-GCM) avant stockage dans MinIO ; seuls le propriétaire et "
          "l'admin peuvent les télécharger. Analyse à la demande : texte, PDF, OCR Tesseract pour les images et PDF "
          "scannés.",
          "Le patient gère ses <b>consentements</b> (portées DOSSIER, HISTORIQUE, CONTEXTE_IA) ; les autres "
          "services les vérifient via <font name='Mono'>/internal/accreditation/consents/check</font>."]),
        ("Consultation (8082 · PostgreSQL)",
         ["Le praticien accrédité publie des <b>créneaux</b> ; le patient <b>réserve</b> (clé d'idempotence pour "
          "éviter les doubles réservations) → événement <font name='Mono'>AppointmentBooked</font>.",
          "Une <b>session</b> ouvre un chat de consultation ; le praticien peut <b>prescrire</b> → événement "
          "<font name='Mono'>PrescriptionIssued</font>.",
          "<b>Historique autorisé</b> : appel interne au dossier médical, uniquement si le patient a donné le "
          "consentement HISTORIQUE."]),
        ("Dossier médical (8083 · MongoDB)",
         ["Le patient tient son dossier (groupe sanguin, allergies, antécédents, notes).",
          "Toute lecture par un tiers exige un <b>consentement actif</b> et est inscrite au <b>journal d'accès</b>, "
          "consultable par le patient.",
          "Consomme <font name='Mono'>PrescriptionIssued</font> pour archiver les ordonnances dans le dossier."]),
        ("Ressources &amp; Approvisionnement (8084 · PostgreSQL + Redis)",
         ["Structures géolocalisées, catalogue de médicaments (admin), <b>stocks versionnés</b> : chaque mise à "
          "jour fournit la version lue (verrou optimiste → 409 en cas de conflit).",
          "Recherche de disponibilité mise en <b>cache Redis</b>, invalidé à chaque mouvement de stock.",
          "Événements <font name='Mono'>StockUpdated</font>, <font name='Mono'>StockCritical</font> (sous le seuil), "
          "<font name='Mono'>CampaignLaunched</font>, <font name='Mono'>DonationReceived</font>, via une outbox."]),
        ("Urgences &amp; Coordination (8085 · MongoDB)",
         ["Le coordinateur ouvre une <b>alerte</b> géolocalisée avec priorité, la fait évoluer (OPEN → IN_PROGRESS → "
          "RESOLVED), déclare des <b>besoins</b> et des <b>interventions</b>.",
          "Les patients déclarent leur disponibilité de <b>donneur</b> ; recherche des donneurs proches.",
          "L'administrateur supervise toutes les alertes ; un coordinateur voit les siennes. Événement "
          "<font name='Mono'>EmergencyAlertOpened</font>."]),
        ("Notification (8086 · MongoDB)",
         ["Consomme les événements (message, rendez-vous, alerte, stock critique, don) et crée des notifications "
          "dans l'application, selon les préférences de l'utilisateur. Le contenu privé n'est jamais transporté."]),
        ("Messagerie (8087 · PostgreSQL)",
         ["Conversations privées entre deux utilisateurs ; seuls les participants y accèdent. Événement "
          "<font name='Mono'>MessageSent</font> (sans le contenu du message) via une outbox."]),
        ("AI Service (8000 · Python FastAPI · PostgreSQL)",
         ["<b>Triage</b> : le patient décrit ses symptômes ; la demande est préparée pour une <b>revue clinique</b> "
          "par un praticien (statut REVIEW_REQUIRED sans modèle configuré). Aucun diagnostic automatique.",
          "<b>Prévision de rupture</b> : alimentée par <font name='Mono'>StockUpdated</font> ; tendance calculée à "
          "partir des observations de stock (confiance faible tant que les données sont rares)."]),
    ]
    for title, items in svc:
        story.append(KeepTogether([p(title, "h2")] + bullets(items)))
    story.append(PageBreak())

    # ---- 6. Sécurité
    story.append(p("6. Sécurité : Keycloak, Gateway et microservices", "h1"))
    story.append(p("La sécurité est appliquée à <b>trois niveaux</b>. Le frontend obtient le jeton, le Gateway "
                   "contrôle l'<b>authentification</b> (qui est l'utilisateur), et chaque microservice contrôle "
                   "l'<b>autorisation</b> (ce qu'il a le droit de faire, sur quelle donnée)."))
    story.append(table([
        ["Niveau", "Ce qui est vérifié", "Mise en œuvre"],
        ["Frontend", "Connexion, jeton à jour, ergonomie par rôle",
         "keycloak-js, Authorization Code + PKCE S256, intercepteur HTTP (Bearer), renouvellement 30 s avant "
         "expiration, guards de route par rôle. <i>N'est pas une barrière de sécurité.</i>"],
        ["API Gateway", "Jeton présent, signé par Keycloak, émis par le realm sanad",
         "OAuth2 Resource Server ; /api/** authentifié, tout le reste refusé (dont /internal/**) ; CORS limité "
         "à localhost:4200 ; 401 sans jeton valide"],
        ["Microservices", "Signature, émetteur, <b>audience sanad-api</b>, rôle, propriété, habilitation, "
                          "consentement", "Chaque service revalide le jeton (zero trust) puis applique ses règles "
                                          "métier ; 403 en cas de refus"],
    ], [26 * mm, 52 * mm, 92 * mm]))
    story.append(p("Flux d'authentification", "h2"))
    story.append(flow_drawing([
        ("Connexion", ["page Keycloak", "(code + PKCE)"]),
        ("Jeton JWT", ["rôles dans", "realm_access"]),
        ("Requête /api", ["Bearer JWT", "via le Gateway"]),
        ("Gateway", ["signature +", "émetteur"]),
        ("Service", ["audience, rôle,", "données, consent."]),
    ]))
    story.append(p("Réglages Keycloak (realm sanad)", "h2"))
    story.append(table([
        ["Élément", "Réglage"],
        ["Client sanad-web", "Public, Authorization Code avec PKCE S256 imposé, flux implicite et mot de passe "
                             "direct désactivés, URL de retour limitées à localhost:4200"],
        ["Client sanad-api", "Audience exigée par chaque service : un jeton émis pour une autre application est refusé"],
        ["Client sanad-internal", "Confidentiel (client credentials) ; son compte de service porte le rôle "
                                  "<b>service</b> ; utilisé pour /internal/**"],
        ["Protection brute force", "Blocage temporaire après 5 échecs (60 s, jusqu'à 15 min)"],
        ["Politique de mot de passe", "12 caractères minimum, minuscule, chiffre, caractère spécial, différent "
                                      "de l'identifiant et de l'e-mail"],
        ["Durées", "Jeton d'accès 5 min, session inactive 30 min, session maximale 10 h, refresh token à usage unique"],
        ["Inscription", "Désactivée : les comptes sont créés par un administrateur"],
    ], [42 * mm, 128 * mm]))
    story.append(p("Appels de service à service", "h2"))
    story += bullets([
        "Les routes <font name='Mono'>/internal/**</font> ne sont <b>pas</b> routées par le Gateway et exigent, "
        "dans chaque service, le rôle de realm <b>service</b>.",
        "Le service appelant obtient un jeton du client <font name='Mono'>sanad-internal</font> (mis en cache "
        "jusqu'à expiration) et transmet l'utilisateur concerné en paramètre ; le service appelé vérifie lui-même "
        "le consentement.",
        "Les services Java écoutent uniquement sur <font name='Mono'>127.0.0.1</font> : ils ne sont pas joignables "
        "depuis le réseau, seul le Gateway sert de point d'entrée.",
    ])
    story.append(p("Secrets", "h2"))
    story.append(p("Aucun mot de passe n'est écrit dans <font name='Mono'>compose.dev.yml</font> : toutes les valeurs "
                   "viennent de <font name='Mono'>Backend/Infrastructure/.env</font>, ignoré par Git (modèle : "
                   "<font name='Mono'>.env.example</font>). Le script de démarrage crée ce fichier avec un secret de "
                   "service aléatoire et transmet à chaque service son propre mot de passe de base. Les justificatifs "
                   "sont chiffrés au repos (AES-GCM)."))
    story.append(PageBreak())

    # ---- 7. Communication
    story.append(p("7. Communication entre services", "h1"))
    story.append(p("Appels synchrones (HTTP)", "h2"))
    story.append(table([
        ["Appelant", "Appelé", "Pourquoi", "Jeton utilisé"],
        ["Consultation", "Accréditation (/habilitations/me)", "Le praticien est-il accrédité ?",
         "Jeton de l'utilisateur (relais)"],
        ["Ressources", "Accréditation (/habilitations/me)", "L'organisation est-elle accréditée ?",
         "Jeton de l'utilisateur (relais)"],
        ["Consultation", "Dossier médical (/internal/.../history)", "Historique pour le praticien de la séance",
         "Compte de service"],
        ["Dossier médical", "Accréditation (/internal/.../consents/check)", "Le patient a-t-il consenti ?",
         "Compte de service"],
    ], [30 * mm, 50 * mm, 52 * mm, 38 * mm]))
    story.append(p("Événements asynchrones (RabbitMQ)", "h2"))
    story.append(p("Chaque domaine publie dans un échange <font name='Mono'>topic</font> durable "
                   "<font name='Mono'>sanad.&lt;contexte&gt;</font> ; chaque consommateur possède sa propre file "
                   "durable. Les événements suivants sont <b>livrés et testés</b> :"))
    story.append(table([
        ["Événement", "Producteur", "Consommateur", "Effet"],
        ["AppointmentBooked", "Consultation", "Notification", "Confirmation de rendez-vous au patient"],
        ["PrescriptionIssued", "Consultation", "Dossier médical", "Ordonnance archivée dans le dossier"],
        ["StockUpdated", "Ressources", "AI Service", "Nouvelle observation pour la prévision de rupture"],
        ["StockCritical", "Ressources", "Notification", "Alerte « stock critique » à la structure"],
        ["DonationReceived", "Ressources", "Notification", "Avis « don reçu » au propriétaire de la campagne"],
        ["EmergencyAlertOpened", "Urgences", "Notification", "Alerte d'urgence au patient concerné"],
        ["MessageSent", "Messagerie", "Notification", "« Nouveau message », sans contenu privé"],
    ], [36 * mm, 28 * mm, 30 * mm, 76 * mm]))
    story.append(p("Fiabilité", "h2"))
    story += bullets([
        "<b>Outbox transactionnelle</b> : l'événement est écrit dans la même transaction que la donnée métier, puis "
        "publié avec confirmation RabbitMQ. Un événement n'est donc jamais perdu si la base est validée.",
        "<b>Livraison au moins une fois</b> : chaque consommateur <b>déduplique par eventId</b>.",
        "<b>Enveloppe commune</b> : eventId, eventType, aggregateId, correlationId, occurredAt, schemaVersion, payload.",
        "<b>Idempotence côté API</b> : réservations et dons acceptent un en-tête <font name='Mono'>Idempotency-Key</font> "
        "; rejouer la requête renvoie le même résultat.",
        "<b>Concurrence</b> : stocks et alertes sont versionnés ; une mise à jour sur une version périmée renvoie 409.",
    ])
    story.append(PageBreak())

    # ---- 8. Parcours métier
    story.append(p("8. Logique de fonctionnement : les parcours métier", "h1"))
    story.append(p("Les parcours ci-dessous décrivent comment les services collaborent. Ils sont tous couverts par le "
                   "test de bout en bout <font name='Mono'>scripts/e2e_smoke.py</font>."))
    flows = [
        ("Parcours 1 — Accréditation d'un professionnel",
         [("Dossier", ["praticien ou", "organisation"]), ("Justificatifs", ["chiffrés", "dans MinIO"]),
          ("Analyse", ["texte, PDF,", "OCR"]), ("Décision", ["admin :", "APPROVED"]),
          ("Habilitation", ["active : accès", "aux actions métier"])],
         "Sans habilitation active, Consultation et Ressources refusent les actions du praticien ou de "
         "l'organisation (403)."),
        ("Parcours 2 — Consultation et prescription",
         [("Créneau", ["publié par le", "praticien"]), ("Réservation", ["patient +", "Idempotency-Key"]),
          ("Notification", ["AppointmentBooked", "→ patient"]), ("Session", ["chat +", "prescription"]),
          ("Dossier", ["PrescriptionIssued", "→ archivage"])],
         "Le praticien peut lire l'historique pendant la séance uniquement avec le consentement HISTORIQUE ; s'il "
         "est retiré, l'accès est coupé immédiatement."),
        ("Parcours 3 — Stock, alerte et prévision",
         [("Stock", ["mise à jour", "versionnée"]), ("Cache", ["Redis", "invalidé"]),
          ("Seuil", ["StockCritical", "si sous le seuil"]), ("Notification", ["« Stock critique »", "→ structure"]),
          ("IA", ["StockUpdated", "→ prévision"])],
         "La recherche de disponibilité (patient) reflète immédiatement le nouveau stock grâce à l'invalidation du "
         "cache."),
        ("Parcours 4 — Campagne et don",
         [("Campagne", ["créée par", "l'organisation"]), ("Don", ["patient +", "Idempotency-Key"]),
          ("Outbox", ["DonationReceived", "publié"]), ("Notification", ["« Don reçu »", "→ organisation"])],
         "Un don rejoué avec la même clé n'est compté qu'une fois."),
        ("Parcours 5 — Urgence",
         [("Alerte", ["coordinateur,", "priorité, position"]), ("Événement", ["EmergencyAlert-", "Opened"]),
          ("Notification", ["→ patient", "concerné"]), ("Suivi", ["IN_PROGRESS,", "besoins, interventions"]),
          ("Donneurs", ["recherche", "à proximité"])],
         "L'administrateur supervise l'ensemble des alertes."),
        ("Parcours 6 — Dossier médical et consentement",
         [("Dossier", ["rempli par", "le patient"]), ("Consentement", ["accordé au", "praticien"]),
          ("Lecture", ["vérifiée via", "Accréditation"]), ("Journal", ["accès tracé,", "visible patient"]),
          ("Retrait", ["accès coupé", "(403)"])],
         "Le patient garde la maîtrise de ses données : il voit qui a lu son dossier et quand."),
    ]
    for title, steps, note in flows:
        story.append(KeepTogether([p(title, "h2"), flow_drawing(steps), p(note, "note"), Spacer(1, 4)]))
    story.append(p("Parcours 7 — Messagerie et assistance IA", "h2"))
    story += bullets([
        "<b>Messagerie</b> : un utilisateur ouvre une conversation avec un autre ; chaque message déclenche "
        "<font name='Mono'>MessageSent</font> et une notification « Nouveau message », sans jamais transporter le texte.",
        "<b>Triage IA</b> : réservé au rôle patient ; la demande est enregistrée (PENDING) puis préparée pour une revue "
        "par un praticien. Le service n'émet aucun diagnostic ni prescription.",
    ])
    story.append(PageBreak())

    # ---- 9. Frontend
    story.append(p("9. Le frontend Angular", "h1"))
    story.append(p("Le frontend est une PWA Angular 21 organisée en <b>une route et un composant par domaine</b>, "
                   "chargés à la demande (lazy loading). Une coquille commune affiche l'en-tête, le menu et la zone "
                   "de contenu."))
    story.append(table([
        ["Route", "Page", "Accès"],
        ["/", "Accueil", "Public"],
        ["/ressources", "Disponibilité, structures, stocks, campagnes, dons", "Connecté"],
        ["/consultations", "Créneaux, rendez-vous, séance, prescription", "Connecté"],
        ["/urgences", "Alertes, besoins, interventions, donneurs", "Connecté"],
        ["/messagerie", "Conversations privées", "Connecté"],
        ["/dossiers", "Dossier médical, ordonnances, journal, consentements", "Connecté"],
        ["/accreditation", "Dossiers, justificatifs, décision", "praticien, organisation, admin"],
        ["/notifications", "Notifications et préférences", "Connecté"],
        ["/ia", "Triage (patient) et prévision de rupture", "Connecté"],
        ["/acces-refuse", "Message de refus", "Public"],
    ], [34 * mm, 90 * mm, 46 * mm]))
    story += bullets([
        "<b>Guard d'authentification</b> : un lien direct sans session renvoie vers Keycloak puis ramène sur la page "
        "demandée.",
        "<b>Guard de rôle</b> : un rôle non autorisé est redirigé vers « Accès refusé » ; le lien est masqué dans le menu.",
        "<b>Intercepteur HTTP</b> : ajoute le jeton à chaque appel /api et le renouvelle automatiquement.",
        "<b>Lectures et enregistrements séparés</b> : une lecture affiche seulement le résultat ; un enregistrement "
        "confirme l'opération puis recharge la page.",
        "La configuration Keycloak est dans <font name='Mono'>src/environments/environment.ts</font>.",
    ])
    story.append(PageBreak())

    # ---- 10. Exploitation
    story.append(p("10. Démarrage et exploitation locale", "h1"))
    story.append(p("Prérequis : Docker Desktop, Java 17, Python 3, Node.js, PowerShell (Tesseract pour l'OCR). "
                   "Depuis la racine du dépôt :"))
    story.append(p("powershell -ExecutionPolicy Bypass -File scripts/start-local.ps1", "code"))
    story.append(p("Le script :"))
    story += bullets([
        "crée <font name='Mono'>Backend/Infrastructure/.env</font> s'il n'existe pas (secret de service aléatoire) ;",
        "démarre Docker Compose (bases, RabbitMQ, Keycloak, MinIO, Redis, Qdrant) ;",
        "lance Config Server et Eureka, puis les huit services Java (liés à 127.0.0.1) avec leurs secrets ;",
        "lance l'AI Service et le serveur Angular, puis attend que chaque port réponde ;",
        "réutilise les processus déjà actifs ; l'option <font name='Mono'>-Rebuild</font> recompile les services "
        "arrêtés. Journaux : <font name='Mono'>output/runtime/</font>.",
    ])
    story.append(p("Données de démonstration", "h2"))
    story.append(p("<font name='Mono'>python scripts/seed_demo.py</font> remplit la plateforme via l'API (donc avec "
                   "les vraies règles et les vrais événements) : 4 structures (Tunis, Ariana, Sfax, Zaghouan), "
                   "8 médicaments, 13 stocks dont certains critiques, 3 campagnes avec dons, 12 créneaux, 2 rendez-vous, "
                   "une séance avec ordonnance, un dossier médical, un consentement, une conversation, 3 alertes et "
                   "un triage. Le script n'est pas idempotent : le relancer crée des doublons."))
    story.append(PageBreak())

    # ---- 11. Tests
    story.append(p("11. Tests et vérification", "h1"))
    story.append(table([
        ["Test", "Commande", "Ce qu'il prouve"],
        ["Bout en bout API", "python scripts/e2e_smoke.py",
         "Tous les parcours métier, refus attendus (403), OCR image et PDF, événements RabbitMQ jusqu'aux "
         "consommateurs, cache Redis, consentement accordé puis retiré"],
        ["Navigateur", "node Frontend/sanad-web/browser-smoke.mjs",
         "Connexion Keycloak et écrans principaux pour les cinq rôles, affichage ordinateur et mobile sans "
         "débordement"],
        ["Compilation frontend", "npm run build (Frontend/sanad-web)", "Typage strict et build de production"],
        ["Tests unitaires Java", "mvnw test (dans chaque service)", "Logique interne des services"],
    ], [34 * mm, 58 * mm, 78 * mm]))
    story.append(p("Contrôles de sécurité vérifiés", "h2"))
    story += bullets([
        "Appel API sans jeton via le Gateway → <b>401</b>.",
        "Jeton d'utilisateur sur une route /internal/** d'un service, même en contournant le Gateway → <b>403</b> ; "
        "jeton du compte de service → <b>200</b>.",
        "Route /internal/** demandée au Gateway → <b>refusée</b>.",
        "Services Java injoignables depuis l'adresse réseau de la machine.",
        "Patient sur /accreditation → page « Accès refusé » ; lien direct sans session → page Keycloak puis retour.",
        "Patient qui tente de créer une structure ou de modifier une alerte → <b>403</b>.",
    ])
    story.append(PageBreak())

    # ---- 12. État et limites
    story.append(p("12. État du projet, limites et travail restant", "h1"))
    story.append(callout("Le parcours local est opérationnel et vérifié. Le projet ne doit cependant pas être présenté "
                         "comme totalement terminé : les points ci-dessous restent à traiter."))
    story.append(Spacer(1, 6))
    story.append(table([
        ["Domaine", "Travail restant"],
        ["Accréditation", "Analyse documentaire automatique sur événement ; événements d'habilitation et de consentement"],
        ["Consultation", "Vidéo intégrée et contrôlée ; résumé clinique automatisé"],
        ["Dossier médical", "Pièces médicales stockées dans MinIO"],
        ["Ressources / Urgences", "Liaison automatique besoins ↔ campagnes ; diffusion ciblée aux donneurs"],
        ["AI Service", "Modèle IA à configurer (AI_MODEL_URL / AI_MODEL_NAME), résumés contextualisés, recherche Qdrant"],
        ["Notification", "Livraison par e-mail"],
        ["Fiabilité", "Reprise bornée et file d'échec (DLQ) par consommateur RabbitMQ"],
        ["Sécurité", "HTTPS/TLS au déploiement ; retirer les mots de passe par défaut des application.yml ; ne pas "
                     "déployer le client de test sanad-e2e-cli"],
        ["Exploitation", "Déploiement partagé, supervision, conteneurisation des services applicatifs"],
    ], [38 * mm, 132 * mm]))
    story.append(p("Avertissement médical", "h2"))
    story.append(p("Aucun résultat du service IA ne constitue un diagnostic ou une prescription : le triage prépare "
                   "uniquement une revue par un praticien."))
    story.append(PageBreak())

    # ---- Annexe
    story.append(p("Annexe — Ports, comptes de test et commandes", "h1"))
    story.append(table([
        ["Composant", "Adresse locale"],
        ["Frontend Angular", "http://localhost:4200"],
        ["API Gateway", "http://localhost:8080"],
        ["Keycloak (console : realm master)", "http://localhost:8180"],
        ["Accréditation / Consultation / Dossier / Ressources", "8081 / 8082 / 8083 / 8084"],
        ["Urgences / Notification / Messagerie / IA", "8085 / 8086 / 8087 / 8000"],
        ["Eureka / Config Server", "8761 / 8888"],
        ["PostgreSQL (messagerie, ressources, consultation, accréditation, IA)", "5432 / 5433 / 5434 / 5435 / 5436"],
        ["MongoDB / Redis / RabbitMQ (AMQP, console)", "27017 / 6379 / 5673, http://localhost:15673"],
        ["MinIO (API, console) / Qdrant", "9000, http://localhost:19001 / 6333"],
    ], [95 * mm, 75 * mm]))
    story.append(p("Comptes de test (développement local uniquement)", "h2"))
    story.append(table([
        ["Identifiant", "Rôle"],
        ["patient.test", "patient"], ["praticien.test", "praticien"], ["organisation.test", "organisation"],
        ["coordinateur.test", "coordinateur"], ["admin.test", "admin"],
    ], [60 * mm, 110 * mm]))
    story.append(p("Mot de passe commun des comptes de test : <font name='Mono'>sanad-test-only-123</font>. "
                   "L'accès administrateur de Keycloak est défini dans <font name='Mono'>.env</font>. Ces comptes "
                   "disparaissent si le volume Keycloak est supprimé.", "note"))
    story.append(p("Commandes utiles", "h2"))
    story.append(p("powershell -ExecutionPolicy Bypass -File scripts/start-local.ps1<br/>"
                   "python scripts/seed_demo.py<br/>"
                   "python scripts/e2e_smoke.py<br/>"
                   "node Frontend/sanad-web/browser-smoke.mjs<br/>"
                   "python scripts/build_rapport_technique.py", "code"))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=18 * mm, bottomMargin=18 * mm, title="Sanad AI — Rapport technique",
                            author="Équipe Sanad AI", subject="Architecture, fonctionnement, sécurité")
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(OUT)


if __name__ == "__main__":
    build()
