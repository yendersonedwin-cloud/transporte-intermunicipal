"""Envía correos de Django mediante la API de Gmail."""

import base64

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.credentials import Credentials
from requests.exceptions import RequestException


class GmailBackend(BaseEmailBackend):
    """Usa la cuenta de Gmail autorizada para enviar los mensajes."""

    def send_messages(self, email_messages):
        """Devuelve la cantidad de mensajes que Gmail aceptó."""
        if not email_messages:
            return 0

        credentials = Credentials(
            token=None,
            refresh_token=settings.GMAIL_REFRESH_TOKEN,
            client_id=settings.GMAIL_CLIENT_ID,
            client_secret=settings.GMAIL_CLIENT_SECRET,
            token_uri="https://oauth2.googleapis.com/token",
        )

        sent = 0
        with AuthorizedSession(credentials) as session:
            for email in email_messages:
                if not email.recipients():
                    continue

                message = email.message()
                if email.bcc:
                    message["Bcc"] = ", ".join(email.bcc)
                raw = base64.urlsafe_b64encode(message.as_bytes(linesep="\r\n")).decode("ascii")

                try:
                    response = session.post(
                        "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
                        json={"raw": raw},
                        timeout=15,
                    )
                    response.raise_for_status()
                except (GoogleAuthError, RequestException):
                    if not self.fail_silently:
                        raise OSError("No se pudo enviar el correo mediante Gmail.") from None
                else:
                    sent += 1

        return sent
