"""Guarda el perfil pendiente hasta confirmar el correo."""

from django.db import migrations, models


class Migration(migrations.Migration):
    """Añade los datos de la solicitud de registro."""

    dependencies = [
        ("accounts", "0004_registrationinvitation"),
    ]

    operations = [
        migrations.AddField(
            model_name="registrationinvitation",
            name="profile",
            field=models.JSONField(default=dict),
        ),
    ]
