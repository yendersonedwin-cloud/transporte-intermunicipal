"""Crea las invitaciones temporales de registro."""

from django.db import migrations, models


class Migration(migrations.Migration):
    """Guarda cada invitación mediante la huella del enlace."""

    dependencies = [
        ("accounts", "0003_alter_user_document"),
    ]

    operations = [
        migrations.CreateModel(
            name="RegistrationInvitation",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("email", models.EmailField(max_length=254)),
                ("token_hash", models.CharField(max_length=64, unique=True)),
                ("expires_at", models.DateTimeField(db_index=True)),
            ],
        ),
    ]
