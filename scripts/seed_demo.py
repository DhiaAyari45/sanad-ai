"""Remplit la pile locale Sanad AI avec des données de démonstration synthétiques.

Utilise les comptes de test patient.test, praticien.test, organisation.test,
coordinateur.test et admin.test (realm Keycloak `sanad`). Toutes les données passent par
le Gateway, donc par les règles métier et les événements RabbitMQ des services.
Usage local uniquement : python scripts/seed_demo.py
"""

import base64
import json
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx

KC = os.getenv("SEED_KEYCLOAK_URL", "http://localhost:8180")
API = os.getenv("SEED_API_URL", "http://127.0.0.1:8080")
PASSWORD = os.getenv("SANAD_TEST_PASSWORD", "sanad-test-only-123")
CLIENT_ID = "sanad-e2e-cli"
client = httpx.Client(timeout=20)


def token(username: str) -> str:
    response = client.post(f"{KC}/realms/sanad/protocol/openid-connect/token", data={
        "grant_type": "password", "client_id": CLIENT_ID,
        "username": username, "password": PASSWORD})
    response.raise_for_status()
    return response.json()["access_token"]


def subject(jwt_token: str) -> str:
    payload = jwt_token.split(".")[1]
    payload += "=" * (-len(payload) % 4)
    return json.loads(base64.urlsafe_b64decode(payload))["sub"]


def api(jwt_token: str, method: str, path: str, ok=(200, 201, 202, 204), **kwargs):
    headers = {"Authorization": f"Bearer {jwt_token}", **kwargs.pop("headers", {})}
    response = client.request(method, API + path, headers=headers, **kwargs)
    if response.status_code not in ok:
        print(f"  ! {method} {path} -> {response.status_code}: {response.text[:200]}")
        return None
    print(f"  ok {method} {path}")
    return response.json() if response.content else {}


patient, practitioner, organisation, coordinator, admin = (
    token(u) for u in ("patient.test", "praticien.test", "organisation.test",
                       "coordinateur.test", "admin.test"))
patient_sub, practitioner_sub = subject(patient), subject(practitioner)

print("Accréditation")
for user_token, category in ((practitioner, "PRATICIEN"), (organisation, "ORGANISATION")):
    dossier = api(user_token, "POST", "/api/accreditation/dossiers", json={"categorie": category})
    if dossier:
        api(admin, "POST", f"/api/accreditation/dossiers/{dossier['id']}/decisions",
            json={"verdict": "APPROVED", "motif": "Compte de démonstration"})
# Un dossier patient laissé en attente, visible par l'administrateur.
api(patient, "POST", "/api/accreditation/dossiers", json={"categorie": "PATIENT"}, ok=(201, 400, 409))

print("Ressources")
structures = []
for name, zone, lon, lat in (
        ("Hôpital Charles Nicolle", "Tunis", 10.1658, 36.8065),
        ("Centre de santé Ariana Ville", "Ariana", 10.1956, 36.8625),
        ("Pharmacie centrale Sfax", "Sfax", 10.7600, 34.7400),
        ("Hôpital régional Zaghouan", "Zaghouan", 10.1429, 36.4029)):
    structure = api(organisation, "POST", "/api/resources/structures",
                    json={"name": name, "zone": zone, "lon": lon, "lat": lat})
    if structure:
        structures.append(structure)

medicines = [("PARA500", "Paracétamol 500 mg"), ("AMOX1G", "Amoxicilline 1 g"),
             ("INSUL100", "Insuline rapide 100 UI/ml"), ("SALBU100", "Salbutamol 100 µg inhalateur"),
             ("METF850", "Metformine 850 mg"), ("IBU400", "Ibuprofène 400 mg"),
             ("OMEP20", "Oméprazole 20 mg"), ("SANG-OPOS", "Poche de sang O+")]
for code, name in medicines:
    api(admin, "POST", "/api/resources/medicines", json={"code": code, "name": name}, ok=(201, 409))

# Stocks : quelques niveaux sous le seuil critique pour déclencher StockCritical.
stock_plan = {
    0: [("PARA500", 450, 50), ("AMOX1G", 120, 30), ("INSUL100", 8, 15), ("SANG-OPOS", 4, 10)],
    1: [("PARA500", 200, 40), ("IBU400", 160, 30), ("SALBU100", 25, 10)],
    2: [("METF850", 300, 60), ("OMEP20", 90, 20), ("INSUL100", 40, 15)],
    3: [("PARA500", 60, 20), ("AMOX1G", 6, 20), ("SALBU100", 3, 5)],
}
for index, rows in stock_plan.items():
    if index >= len(structures):
        continue
    for code, quantity, threshold in rows:
        api(organisation, "PATCH", f"/api/resources/structures/{structures[index]['id']}/stocks/{code}",
            json={"delta": quantity, "version": 0, "seuilCritique": threshold}, ok=(200, 409))

for target, gift in ((50, 12), (20, 5), (100, 30)):
    campaign = api(organisation, "POST", "/api/resources/campaigns",
                   json={"besoinId": str(uuid4()), "quantiteCible": target})
    if campaign:
        api(patient, "POST", f"/api/resources/campaigns/{campaign['id']}/donations",
            json={"quantite": gift}, headers={"Idempotency-Key": str(uuid4())})

print("Consultations")
base = (datetime.now(timezone.utc) + timedelta(days=1)).replace(hour=8, minute=0, second=0, microsecond=0)
slots = []
for day in range(3):
    for hour in (0, 1, 2, 5):
        start = base + timedelta(days=day, hours=hour)
        slot = api(practitioner, "POST", "/api/consultations/slots",
                   json={"debut": start.isoformat(), "fin": (start + timedelta(minutes=45)).isoformat()},
                   ok=(201, 409))
        if slot:
            slots.append(slot)
session = None
for slot in slots[:2]:
    appointment = api(patient, "POST", "/api/consultations/appointments", json={"creneauId": slot["id"]},
                      headers={"Idempotency-Key": str(uuid4())})
    if appointment and session is None:
        session = api(patient, "POST", f"/api/consultations/appointments/{appointment['id']}/session", json={})
if session:
    path = f"/api/consultations/sessions/{session['id']}"
    api(patient, "POST", f"{path}/messages", json={"content": "Bonjour docteur, j'ai de la fièvre depuis deux jours."})
    api(practitioner, "POST", f"{path}/messages", json={"content": "Bonjour, prenez votre température matin et soir."})
    api(practitioner, "POST", f"{path}/prescriptions",
        json={"codeMedicament": "PARA500", "quantite": 2, "instructions": "1 comprimé toutes les 6 h si fièvre, max 4/jour"})

print("Dossier médical et consentement")
api(patient, "PUT", "/api/records/me", json={
    "groupeSanguin": "O+", "allergies": ["Pénicilline"],
    "antecedents": ["Asthme léger depuis l'enfance"], "notes": "Données de démonstration"})
api(patient, "POST", "/api/accreditation/consents",
    json={"beneficiaireSub": practitioner_sub, "portee": "DOSSIER"}, ok=(201, 409))

print("Messagerie")
conversation = api(patient, "POST", "/api/messaging/conversations",
                   json={"participantSub": practitioner_sub}, ok=(201,))
if conversation is None:
    page = api(patient, "GET", "/api/messaging/conversations?page=0&size=100") or {"content": []}
    conversation = next((c for c in page["content"]
                         if practitioner_sub in (c["participantOneSub"], c["participantTwoSub"])), None)
if conversation:
    url = f"/api/messaging/conversations/{conversation['id']}/messages"
    api(patient, "POST", url, json={"content": "Merci pour la consultation de ce matin."})
    api(practitioner, "POST", url, json={"content": "Avec plaisir, revenez vers moi si la fièvre persiste."})

print("Urgences")
for lon, lat, priority, need in ((10.18, 36.80, "HIGH", ("SANG-OPOS", 6)),
                                 (10.76, 34.74, "MEDIUM", ("INSUL100", 10)),
                                 (10.14, 36.40, "LOW", ("PARA500", 20))):
    alert = api(coordinator, "POST", "/api/emergencies/alerts",
                json={"patientSub": patient_sub, "lon": lon, "lat": lat, "priorite": priority})
    if alert:
        if priority == "HIGH":
            api(coordinator, "PATCH", f"/api/emergencies/alerts/{alert['_id']}",
                json={"status": "IN_PROGRESS", "version": 0})
        api(coordinator, "POST", f"/api/emergencies/alerts/{alert['_id']}/needs",
            json={"codeMedicament": need[0], "quantite": need[1]})

print("IA")
api(patient, "POST", "/api/ai/triages",
    json={"symptomes": "Fièvre à 38,5 °C, toux sèche et fatigue depuis deux jours."})

print("Données de démonstration injectées.")
