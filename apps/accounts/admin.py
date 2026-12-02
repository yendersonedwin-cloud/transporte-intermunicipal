"""Administración de perfiles con los formularios seguros de Django."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _

from .models import User


@admin.register(User)
class AccountAdmin(UserAdmin):
    """Permite administrar identidad y permisos con contraseñas protegidas."""

    list_display = ("email", "name", "is_staff", "is_active")
    ordering = ("email",)
    search_fields = ("email", "name", "document")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (_("Identidad"), {"fields": ("name", "document_type", "document", "phone")}),
        (
            _("Permisos"),
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
    )
    add_fieldsets = (
        (
            None,
            {
                "fields": (
                    "email",
                    "name",
                    "document_type",
                    "document",
                    "phone",
                    "password1",
                    "password2",
                )
            },
        ),
    )
