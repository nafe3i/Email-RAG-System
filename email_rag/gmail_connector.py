# ============================================================
#  gmail_connector.py  —  Lecture & envoi d'emails via Gmail API
# ============================================================
#
#  Prérequis :
#    pip install google-auth google-auth-oauthlib google-api-python-client
#
#  1. Va sur https://console.cloud.google.com/
#  2. Crée un projet → Active "Gmail API"
#  3. Credentials → OAuth 2.0 Client ID → Desktop App
#  4. Télécharge credentials.json → mets-le dans ./credentials/
# ============================================================

import os
import base64
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from config.settings import (
    GMAIL_CREDENTIALS_FILE,
    GMAIL_TOKEN_FILE,
    GMAIL_SCOPES,
    GMAIL_MAX_RESULTS,
    GMAIL_LABEL_FILTER,
)


class GmailConnector:
    """Gère l'authentification et les opérations Gmail."""

    def __init__(self):
        self.service = self._authenticate()

    # ----------------------------------------------------------
    # Authentification OAuth2
    # ----------------------------------------------------------
    def _authenticate(self):
        creds = None

        # Charge le token existant si disponible
        if os.path.exists(GMAIL_TOKEN_FILE):
            creds = Credentials.from_authorized_user_file(GMAIL_TOKEN_FILE, GMAIL_SCOPES)

        # Rafraîchit ou crée un nouveau token
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    GMAIL_CREDENTIALS_FILE, GMAIL_SCOPES
                )
                creds = flow.run_local_server(port=0)

            # Sauvegarde le token pour les prochaines exécutions
            with open(GMAIL_TOKEN_FILE, "w") as f:
                f.write(creds.to_json())

        return build("gmail", "v1", credentials=creds)

    # ----------------------------------------------------------
    # Lecture des emails
    # ----------------------------------------------------------
    def fetch_emails(self, max_results: int = GMAIL_MAX_RESULTS) -> list[dict]:
        """
        Récupère les emails non lus de la boîte de réception.
        Retourne une liste de dicts avec : id, subject, sender, body, date.
        """
        results = self.service.users().messages().list(
            userId="me",
            labelIds=[GMAIL_LABEL_FILTER, "UNREAD"],
            maxResults=max_results,
        ).execute()

        messages = results.get("messages", [])
        emails = []

        for msg_ref in messages:
            email_data = self._parse_email(msg_ref["id"])
            if email_data:
                emails.append(email_data)

        print(f"[Gmail] {len(emails)} email(s) récupéré(s)")
        return emails

    def _parse_email(self, msg_id: str) -> dict | None:
        """Extrait les champs utiles d'un message Gmail."""
        try:
            msg = self.service.users().messages().get(
                userId="me", id=msg_id, format="full"
            ).execute()

            headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
            body = self._extract_body(msg["payload"])

            return {
                "id":      msg_id,
                "subject": headers.get("Subject", "(sans objet)"),
                "sender":  headers.get("From", "inconnu"),
                "date":    headers.get("Date", ""),
                "body":    body,
                # Texte combiné utilisé pour l'embedding
                "full_text": f"Objet: {headers.get('Subject', '')}\n\n{body}",
            }
        except Exception as e:
            print(f"[Gmail] Erreur parsing email {msg_id}: {e}")
            return None

    def _extract_body(self, payload: dict) -> str:
        """Extrait le corps textuel d'un payload Gmail (gère multipart)."""
        if "parts" in payload:
            for part in payload["parts"]:
                if part["mimeType"] == "text/plain":
                    data = part["body"].get("data", "")
                    return base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
            # Fallback : prend la première partie
            data = payload["parts"][0]["body"].get("data", "")
            return base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")

        data = payload["body"].get("data", "")
        return base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")

    # ----------------------------------------------------------
    # Envoi de réponse
    # ----------------------------------------------------------
    def send_reply(self, original_email: dict, reply_body: str) -> bool:
        """
        Envoie une réponse à un email original.
        Retourne True si l'envoi réussit.
        """
        try:
            msg = MIMEMultipart()
            msg["To"]      = original_email["sender"]
            msg["Subject"] = f"Re: {original_email['subject']}"
            msg["In-Reply-To"] = original_email["id"]

            msg.attach(MIMEText(reply_body, "plain", "utf-8"))

            raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
            self.service.users().messages().send(
                userId="me", body={"raw": raw}
            ).execute()

            print(f"[Gmail] Réponse envoyée à {original_email['sender']}")
            return True

        except Exception as e:
            print(f"[Gmail] Erreur envoi: {e}")
            return False

    # ----------------------------------------------------------
    # Marquer comme lu
    # ----------------------------------------------------------
    def mark_as_read(self, msg_id: str):
        """Retire le label UNREAD d'un email."""
        self.service.users().messages().modify(
            userId="me",
            id=msg_id,
            body={"removeLabelIds": ["UNREAD"]},
        ).execute()
