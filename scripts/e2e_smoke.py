"""Exercise the local Sanad stack with synthetic users and data only.

Requires Docker Compose, every Java service, the gateway and the AI service.
The test client uses password grants solely for this local smoke test.
"""

from datetime import datetime, timedelta, timezone
from io import BytesIO
import os
import time
from uuid import uuid4

import httpx
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


KC = os.getenv("E2E_KEYCLOAK_URL", "http://localhost:8180")
API = os.getenv("E2E_API_URL", "http://127.0.0.1:8080")
ADMIN_PASSWORD = os.getenv("KEYCLOAK_ADMIN_PASSWORD", "admin_dev_change_me")
TEST_PASSWORD = os.getenv("SANAD_E2E_PASSWORD", "sanad-test-only-123")
CLIENT_ID = "sanad-e2e-cli"
client = httpx.Client(timeout=15)


def checked(response: httpx.Response, expected: int) -> dict:
    if response.status_code != expected:
        raise AssertionError(f"{response.request.method} {response.request.url}: "
                             f"expected {expected}, got {response.status_code}: {response.text[:500]}")
    return response.json() if response.content else {}


def admin_api(token: str, method: str, path: str, **kwargs) -> httpx.Response:
    return client.request(method, f"{KC}/admin/realms/sanad{path}",
                          headers={"Authorization": f"Bearer {token}"}, **kwargs)


admin_token = checked(client.post(f"{KC}/realms/master/protocol/openid-connect/token", data={
    "grant_type": "password", "client_id": "admin-cli", "username": "admin",
    "password": ADMIN_PASSWORD}), 200)["access_token"]

existing = checked(admin_api(admin_token, "GET", f"/clients?clientId={CLIENT_ID}"), 200)
if not existing:
    checked(admin_api(admin_token, "POST", "/clients", json={
        "clientId": CLIENT_ID, "enabled": True, "publicClient": True,
        "standardFlowEnabled": False, "directAccessGrantsEnabled": True,
        "protocol": "openid-connect", "protocolMappers": [{
            "name": "sanad-api-audience", "protocol": "openid-connect",
            "protocolMapper": "oidc-audience-mapper", "consentRequired": False,
            "config": {"included.client.audience": "sanad-api", "access.token.claim": "true",
                       "id.token.claim": "false"}
        }]
    }), 201)


def user_token(username: str, role: str) -> str:
    users = checked(admin_api(admin_token, "GET", f"/users?username={username}&exact=true"), 200)
    if not users:
        checked(admin_api(admin_token, "POST", "/users", json={
            "username": username, "enabled": True,
            "credentials": [{"type": "password", "value": TEST_PASSWORD, "temporary": False}]
        }), 201)
        users = checked(admin_api(admin_token, "GET", f"/users?username={username}&exact=true"), 200)
    user_id = users[0]["id"]
    checked(admin_api(admin_token, "PUT", f"/users/{user_id}", json={
        **users[0], "firstName": "Sanad", "lastName": role.capitalize(),
        "email": f"{username}@example.test", "emailVerified": True,
        "requiredActions": [], "enabled": True}), 204)
    checked(admin_api(admin_token, "PUT", f"/users/{user_id}/reset-password", json={
        "type": "password", "value": TEST_PASSWORD, "temporary": False}), 204)
    role_data = checked(admin_api(admin_token, "GET", f"/roles/{role}"), 200)
    response = admin_api(admin_token, "POST", f"/users/{user_id}/role-mappings/realm", json=[role_data])
    if response.status_code not in (204, 409):
        checked(response, 204)
    token = checked(client.post(f"{KC}/realms/sanad/protocol/openid-connect/token", data={
        "grant_type": "password", "client_id": CLIENT_ID, "username": username,
        "password": TEST_PASSWORD}), 200)["access_token"]
    return token


patient = user_token("sanad-e2e-patient-" + uuid4().hex[:8], "patient")
user_token("sanad-e2e-ui-patient", "patient")
practitioner = user_token("sanad-e2e-practitioner", "praticien")
admin = user_token("sanad-e2e-admin", "admin")
organisation = user_token("sanad-e2e-organisation", "organisation")
coordinator = user_token("sanad-e2e-coordinator", "coordinateur")
import jwt
print("E2E token audience and issuer:", jwt.decode(practitioner, options={"verify_signature": False}).get("aud"),
      jwt.decode(practitioner, options={"verify_signature": False}).get("iss"))


def api(token: str, method: str, path: str, expected: int, **kwargs) -> dict:
    headers = {"Authorization": f"Bearer {token}"}
    headers.update(kwargs.pop("headers", {}))
    result = checked(client.request(method, API + path, headers=headers, **kwargs), expected)
    print(f"OK {method} {path} ({expected})")
    return result


def approve_account(token: str, category: str, upload: bool = False) -> None:
    dossier = api(token, "POST", "/api/accreditation/dossiers", 201,
                  json={"categorie": category})
    assert any(row["id"] == dossier["id"] for row in
               api(admin, "GET", "/api/accreditation/dossiers", 200))
    if upload:
        proof = b"Synthetic test document only"
        document = api(token, "POST", f"/api/accreditation/dossiers/{dossier['id']}/justificatifs", 201,
            files={"file": ("synthetic-proof.txt", proof, "text/plain")})
        path = f"/api/accreditation/dossiers/{dossier['id']}/justificatifs/{document['id']}/download"
        downloaded = client.get(API + path, headers={"Authorization": f"Bearer {admin}"})
        assert downloaded.status_code == 200 and downloaded.content == proof
        print("OK téléchargement justificatif chiffré")
        api(patient, "GET", path, 403)
        api(patient, "POST", path.replace("/download", "/analyze"), 403)
        text_result = api(admin, "POST", path.replace("/download", "/analyze"), 200)
        assert "Synthetic test document" in text_result["analysisText"]
        image = Image.new("RGB", (600, 150), "white")
        ImageDraw.Draw(image).text((20, 25), "SANAD OCR",
                                  font=ImageFont.load_default(size=72), fill="black")
        image_bytes = BytesIO()
        image.save(image_bytes, format="PNG")
        picture = api(token, "POST", f"/api/accreditation/dossiers/{dossier['id']}/justificatifs", 201,
            files={"file": ("synthetic-proof.png", image_bytes.getvalue(), "image/png")})
        ocr = api(admin, "POST", f"/api/accreditation/dossiers/{dossier['id']}/justificatifs/{picture['id']}/analyze", 200)
        assert "SANAD" in ocr["analysisText"].upper(), ocr
        print("OK OCR justificatif image")
        text_pdf = BytesIO()
        pdf = canvas.Canvas(text_pdf)
        pdf.drawString(72, 720, "SANAD PDF TEXTE")
        pdf.save()
        text_document = api(token, "POST", f"/api/accreditation/dossiers/{dossier['id']}/justificatifs", 201,
            files={"file": ("synthetic-proof.pdf", text_pdf.getvalue(), "application/pdf")})
        extracted = api(admin, "POST", f"/api/accreditation/dossiers/{dossier['id']}/justificatifs/{text_document['id']}/analyze", 200)
        assert extracted["method"] == "PDF_TEXT" and "SANAD PDF" in extracted["analysisText"]
        scanned_pdf = BytesIO()
        pdf = canvas.Canvas(scanned_pdf)
        pdf.drawImage(ImageReader(BytesIO(image_bytes.getvalue())), 72, 620, width=400, height=100)
        pdf.save()
        scan_document = api(token, "POST", f"/api/accreditation/dossiers/{dossier['id']}/justificatifs", 201,
            files={"file": ("synthetic-scan.pdf", scanned_pdf.getvalue(), "application/pdf")})
        scan = api(admin, "POST", f"/api/accreditation/dossiers/{dossier['id']}/justificatifs/{scan_document['id']}/analyze", 200)
        assert scan["method"] == "OCR_PDF" and "SANAD" in scan["analysisText"].upper(), scan
        print("OK extraction PDF et OCR PDF scanné")
    api(admin, "POST", f"/api/accreditation/dossiers/{dossier['id']}/decisions", 201,
        json={"verdict": "APPROVED", "motif": "Validation technique E2E"})
    api(token, "GET", "/api/accreditation/habilitations/me", 200)


approve_account(practitioner, "PRATICIEN", upload=True)
approve_account(organisation, "ORGANISATION")


facility = api(organisation, "POST", "/api/resources/structures", 201,
               json={"name": "Centre E2E", "zone": "Tunis", "lon": 10.18, "lat": 36.8})
api(patient, "POST", "/api/resources/structures", 403,
    json={"name": "Refus attendu", "zone": "Tunis", "lon": 10.18, "lat": 36.8})
code = "E2E-" + uuid4().hex[:8]
api(admin, "POST", "/api/resources/medicines", 201,
    json={"code": code, "name": "Médicament test"})
stock = api(organisation, "PATCH", f"/api/resources/structures/{facility['id']}/stocks/{code}", 200,
            json={"delta": 20, "version": 0, "seuilCritique": 5})
assert stock["quantity"] == 20
for _ in range(20):
    response = client.get(API + "/api/ai/shortage-forecasts", params={
        "codeMedicament": code, "structureId": facility["id"]},
        headers={"Authorization": f"Bearer {organisation}"})
    if response.status_code == 200:
        forecast = checked(response, 200)
        assert forecast["quantity"] == 20
        print("OK StockUpdated RabbitMQ -> AI forecast")
        break
    if response.status_code != 404:
        checked(response, 200)
    time.sleep(1)
else:
    raise AssertionError("StockUpdated n'a pas produit de prévision IA")
availability_path = f"/api/resources/medicines?q={code}&zone=Tunis"
assert any(row["code"] == code and row["quantity"] == 20
           for row in api(patient, "GET", availability_path, 200))
assert any(row["code"] == code and row["quantity"] == 20
           for row in api(patient, "GET", availability_path, 200))
api(organisation, "PATCH", f"/api/resources/structures/{facility['id']}/stocks/{code}", 409,
    json={"delta": -1, "version": 0, "seuilCritique": 5})
critical_stock = api(organisation, "PATCH", f"/api/resources/structures/{facility['id']}/stocks/{code}", 200,
    json={"delta": -17, "version": 1, "seuilCritique": 5})
assert critical_stock["quantity"] == 3
assert any(row["code"] == code and row["quantity"] == 3
           for row in api(patient, "GET", availability_path, 200))
print("OK disponibilité Redis invalidée après stock")
for _ in range(15):
    notifications = api(organisation, "GET", "/api/notifications/me", 200)
    if any(n.get("medicineCode") == code and n.get("quantity") == 3 for n in notifications):
        print("OK StockCritical RabbitMQ -> notification structure")
        break
    time.sleep(1)
else:
    raise AssertionError("StockCritical n'a pas produit de notification")
for _ in range(15):
    response = client.get(API + "/api/ai/shortage-forecasts", params={
        "codeMedicament": code, "structureId": facility["id"]},
        headers={"Authorization": f"Bearer {organisation}"})
    if response.status_code == 200 and response.json()["quantity"] == 3:
        print("OK deuxième observation de stock dans AI Service")
        break
    time.sleep(1)
else:
    raise AssertionError("La deuxième observation de stock n'est pas arrivée dans AI Service")
assert any(row["code"] == code for row in api(patient, "GET", "/api/resources/medicines?q=E2E&zone=Tunis", 200))

campaign = api(organisation, "POST", "/api/resources/campaigns", 201,
               json={"besoinId": str(uuid4()), "quantiteCible": 10})
donation_key = str(uuid4())
donation = api(patient, "POST", f"/api/resources/campaigns/{campaign['id']}/donations", 201,
    json={"quantite": 2}, headers={"Idempotency-Key": donation_key})
replayed = api(patient, "POST", f"/api/resources/campaigns/{campaign['id']}/donations", 201,
    json={"quantite": 2}, headers={"Idempotency-Key": donation_key})
assert replayed["id"] == donation["id"]
for _ in range(15):
    notifications = api(organisation, "GET", "/api/notifications/me", 200)
    matching = [n for n in notifications if n.get("donationId") == donation["id"]]
    if matching:
        assert len(matching) == 1 and matching[0]["campaignId"] == campaign["id"]
        print("OK DonationReceived RabbitMQ -> notification organisation")
        break
    time.sleep(1)
else:
    raise AssertionError("DonationReceived n'a pas produit de notification")

start = datetime.now(timezone.utc) + timedelta(days=2, hours=int(uuid4().hex[:8], 16) % 8760)
slot = api(practitioner, "POST", "/api/consultations/slots", 201,
           json={"debut": start.isoformat(), "fin": (start + timedelta(hours=1)).isoformat()})
appointment = api(patient, "POST", "/api/consultations/appointments", 201,
                  json={"creneauId": slot["id"]}, headers={"Idempotency-Key": str(uuid4())})
for _ in range(15):
    notifications = api(patient, "GET", "/api/notifications/me", 200)
    if any(n.get("appointmentId") == appointment["id"] for n in notifications):
        print("OK AppointmentBooked RabbitMQ -> notification patient")
        break
    time.sleep(1)
else:
    raise AssertionError("AppointmentBooked n'a pas produit de notification patient")
session = api(patient, "POST", f"/api/consultations/appointments/{appointment['id']}/session", 201,
              json={})
api(patient, "POST", f"/api/consultations/sessions/{session['id']}/messages", 201,
    json={"content": "Bonjour, message de test."})

import jwt
patient_sub = jwt.decode(patient, options={"verify_signature": False})["sub"]
practitioner_sub = jwt.decode(practitioner, options={"verify_signature": False})["sub"]
prescription_path = f"/api/consultations/sessions/{session['id']}/prescriptions"
api(patient, "POST", prescription_path, 403,
    json={"codeMedicament": code, "quantite": 1, "instructions": "Test uniquement"})
prescription = api(practitioner, "POST", prescription_path, 201,
    json={"codeMedicament": code, "quantite": 1, "instructions": "Test uniquement"})
projected_path = f"/api/records/{patient_sub}/prescriptions"
for _ in range(15):
    projected = api(patient, "GET", projected_path, 200)
    if any(row.get("_id") == prescription["id"] for row in projected):
        print("OK PrescriptionIssued RabbitMQ -> dossier médical")
        break
    time.sleep(1)
else:
    raise AssertionError("PrescriptionIssued n'a pas été archivée")
api(practitioner, "GET", projected_path, 403)
api(patient, "PUT", "/api/records/me", 200,
    json={"groupeSanguin": "O+", "allergies": [], "antecedents": [], "notes": "Données de test"})
history_consent = api(patient, "POST", "/api/accreditation/consents", 201,
    json={"beneficiaireSub": practitioner_sub, "portee": "HISTORIQUE"})
history = api(practitioner, "GET", f"/api/consultations/sessions/{session['id']}/history", 200)
assert history["historyAvailable"] and history["history"]["patientSub"] == patient_sub
api(patient, "GET", f"/api/consultations/sessions/{session['id']}/history", 403)
api(patient, "DELETE", f"/api/accreditation/consents/{history_consent['id']}", 204)
history = api(practitioner, "GET", f"/api/consultations/sessions/{session['id']}/history", 200)
assert history == {"historyAvailable": False, "reason": "CONSENT_REQUIRED"}
consent = api(patient, "POST", "/api/accreditation/consents", 201,
    json={"beneficiaireSub": practitioner_sub, "portee": "DOSSIER"})
record = api(practitioner, "GET", f"/api/records/{patient_sub}", 200)
assert record["groupeSanguin"] == "O+"
assert any(row.get("_id") == prescription["id"]
           for row in api(practitioner, "GET", projected_path, 200))
api(patient, "DELETE", f"/api/accreditation/consents/{consent['id']}", 204)
api(practitioner, "GET", f"/api/records/{patient_sub}", 403)
api(practitioner, "GET", projected_path, 403)

response = client.post(API + "/api/messaging/conversations",
    headers={"Authorization": f"Bearer {patient}"}, json={"participantSub": practitioner_sub})
if response.status_code == 409:
    page = api(patient, "GET", "/api/messaging/conversations?page=0&size=100", 200)
    conversation = next(c for c in page["content"] if practitioner_sub in
        (c["participantOneSub"], c["participantTwoSub"]))
else:
    conversation = checked(response, 201)
    print("OK POST /api/messaging/conversations (201)")
api(patient, "POST", f"/api/messaging/conversations/{conversation['id']}/messages", 201,
    json={"content": "Message test sans contenu dans l'événement."})

alert = api(coordinator, "POST", "/api/emergencies/alerts", 201,
            json={"patientSub": patient_sub, "lon": 10.18, "lat": 36.8, "priorite": "HIGH"})
for _ in range(15):
    notifications = api(patient, "GET", "/api/notifications/me", 200)
    if any(n.get("alertId") == alert["_id"] for n in notifications):
        print("OK EmergencyAlertOpened RabbitMQ -> notification patient")
        break
    time.sleep(1)
else:
    raise AssertionError("EmergencyAlertOpened n'a pas produit de notification patient")
api(coordinator, "PATCH", f"/api/emergencies/alerts/{alert['_id']}", 200,
    json={"status": "IN_PROGRESS", "version": 0})
api(coordinator, "POST", f"/api/emergencies/alerts/{alert['_id']}/needs", 201,
    json={"codeMedicament": code, "quantite": 2})
api(patient, "POST", "/api/ai/triages", 202,
    json={"symptomes": "Symptômes synthétiques pour une vérification technique."})
api(organisation, "POST", "/api/ai/triages", 403,
    json={"symptomes": "Demande refusée hors rôle patient."})

for _ in range(15):
    notifications = api(practitioner, "GET", "/api/notifications/me", 200)
    if any(n.get("title") == "Nouveau message" for n in notifications):
        print("OK notification RabbitMQ")
        break
    time.sleep(1)
else:
    raise AssertionError("MessageSent n'a pas produit de notification")

print("Sanad local end-to-end smoke passed")
