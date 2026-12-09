"""Pruebas del envío de correos mediante la API de Gmail."""

import base64
from unittest.mock import patch

import pytest
from django.core.mail import EmailMessage
from django.test import override_settings
from google.auth.exceptions import GoogleAuthError
from requests.exceptions import HTTPError, Timeout

from apps.accounts.gmail_backend import GmailBackend


# Credenciales ficticias exclusivas para las pruebas.
@pytest.fixture(autouse=True)
def gmail_settings():
    """Configura credenciales ficticias para cada prueba."""
    with override_settings(
        GMAIL_CLIENT_ID="test-client-id",
        GMAIL_CLIENT_SECRET="test-client-secret",
        GMAIL_REFRESH_TOKEN="test-refresh-token",
    ):
        yield


def make_email():
    """Construye un correo de prueba."""
    return EmailMessage(
        subject="Activa tu cuenta en Via Andina",
        body="Este es un mensaje de prueba.",
        from_email="remitente@example.com",
        to=["pasajero@example.com"],
    )


@patch("apps.accounts.gmail_backend.AuthorizedSession")
def test_send_email_success(mock_session):
    """Comprueba que Gmail acepta correctamente un correo."""
    session = mock_session.return_value.__enter__.return_value

    backend = GmailBackend()
    result = backend.send_messages([make_email()])

    assert result == 1

    session.post.assert_called_once()

    args, kwargs = session.post.call_args

    assert args[0] == ("https://gmail.googleapis.com/gmail/v1/users/me/messages/send")
    assert kwargs["timeout"] == 15

    # Decodifica el mensaje enviado para comprobar su contenido.
    raw = kwargs["json"]["raw"]
    message = base64.urlsafe_b64decode(raw).decode("utf-8")

    assert "pasajero@example.com" in message
    assert "Activa tu cuenta en Via Andina" in message


@patch("apps.accounts.gmail_backend.AuthorizedSession")
def test_send_multiple_emails(mock_session):
    """Comprueba el envío de varios correos."""
    session = mock_session.return_value.__enter__.return_value

    backend = GmailBackend()
    result = backend.send_messages([make_email(), make_email()])

    assert result == 2
    assert session.post.call_count == 2


@patch("apps.accounts.gmail_backend.AuthorizedSession")
def test_empty_messages(mock_session):
    """Comprueba que no se realiza una conexión sin mensajes."""
    backend = GmailBackend()

    assert backend.send_messages([]) == 0
    mock_session.assert_not_called()


@patch("apps.accounts.gmail_backend.AuthorizedSession")
def test_email_without_recipients(mock_session):
    """Comprueba que no se envían correos sin destinatarios."""
    session = mock_session.return_value.__enter__.return_value

    email = EmailMessage(
        subject="Prueba",
        body="Mensaje sin destinatarios.",
        to=[],
    )

    backend = GmailBackend()

    assert backend.send_messages([email]) == 0
    session.post.assert_not_called()


@patch("apps.accounts.gmail_backend.AuthorizedSession")
def test_http_error(mock_session):
    """Comprueba el manejo de una respuesta HTTP fallida."""
    session = mock_session.return_value.__enter__.return_value
    session.post.return_value.raise_for_status.side_effect = HTTPError("Error simulado de Gmail")

    backend = GmailBackend(fail_silently=False)

    with pytest.raises(OSError, match="No se pudo enviar el correo"):
        backend.send_messages([make_email()])


@patch("apps.accounts.gmail_backend.AuthorizedSession")
def test_connection_timeout(mock_session):
    """Comprueba el manejo de un tiempo de espera agotado."""
    session = mock_session.return_value.__enter__.return_value
    session.post.side_effect = Timeout("Tiempo agotado")

    backend = GmailBackend(fail_silently=False)

    with pytest.raises(OSError, match="No se pudo enviar el correo"):
        backend.send_messages([make_email()])


@patch("apps.accounts.gmail_backend.AuthorizedSession")
def test_oauth_error(mock_session):
    """Comprueba el manejo de errores de autorización OAuth."""
    session = mock_session.return_value.__enter__.return_value
    session.post.side_effect = GoogleAuthError("Token invalido")

    backend = GmailBackend(fail_silently=False)

    with pytest.raises(OSError, match="No se pudo enviar el correo"):
        backend.send_messages([make_email()])


@patch("apps.accounts.gmail_backend.AuthorizedSession")
def test_fail_silently(mock_session):
    """Comprueba que los errores pueden manejarse silenciosamente."""
    session = mock_session.return_value.__enter__.return_value
    session.post.side_effect = HTTPError("Error simulado")

    backend = GmailBackend(fail_silently=True)

    assert backend.send_messages([make_email()]) == 0
