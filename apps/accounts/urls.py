"""Recorridos de acceso, recuperación y cambio de contraseña."""

from django.contrib.auth import views as auth
from django.urls import path, reverse_lazy

from .limits import limit_attempts
from .views import home, signup

app_name = "accounts"
form_template = "accounts/form.html"
urlpatterns = [
    path("", home, name="home"),
    path("register/", signup, name="signup"),
    path(
        "login/",
        limit_attempts("login", 10)(
            auth.LoginView.as_view(template_name=form_template, extra_context={"screen": "login"})
        ),
        name="login",
    ),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path(
        "password/reset/",
        limit_attempts("reset", 5)(
            auth.PasswordResetView.as_view(
                template_name=form_template,
                extra_context={"screen": "reset"},
                email_template_name="accounts/reset_email.txt",
                subject_template_name="accounts/subject.txt",
                success_url=reverse_lazy("accounts:sent"),
            )
        ),
        name="reset",
    ),
    path(
        "password/sent/",
        auth.PasswordResetDoneView.as_view(template_name="accounts/sent.html"),
        name="sent",
    ),
    path(
        "password/reset/<uidb64>/<token>/",
        auth.PasswordResetConfirmView.as_view(
            template_name=form_template,
            extra_context={"screen": "confirm"},
            success_url=reverse_lazy("accounts:login"),
        ),
        name="confirm",
    ),
    path(
        "password/change/",
        auth.PasswordChangeView.as_view(
            template_name=form_template,
            extra_context={"screen": "change"},
            success_url=reverse_lazy("accounts:home"),
        ),
        name="change",
    ),
]
