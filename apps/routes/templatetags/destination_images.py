"""Resolve destination photographs without changing the route views."""

from django import template
from django.conf import settings
from django.contrib.staticfiles import finders
from django.contrib.staticfiles.storage import staticfiles_storage
from django.templatetags.static import static
from django.utils.text import slugify

register = template.Library()

IMAGE_DIRECTORY = "core/images/destinations"
IMAGE_EXTENSIONS = ("webp", "jpg", "jpeg", "png")
DEFAULT_IMAGE = "core/images/hero.webp"


def image_exists(path):
    """Look in collected assets or app static directories as appropriate."""
    if not settings.DEBUG:
        manifest = getattr(staticfiles_storage, "hashed_files", None)
        if manifest is not None:
            return path in manifest
    if finders.find(path):
        return True
    return bool(settings.STATIC_ROOT and staticfiles_storage.exists(path))


@register.simple_tag
def destination_image(city):
    """Return the static URL of a city photo, or the existing hero image."""
    slug = slugify(city or "")
    if slug:
        # Accept both santa-marta.jpg and santa marta.jpg.
        names = dict.fromkeys((slug, slug.replace("-", " ")))
        for name in names:
            for extension in IMAGE_EXTENSIONS:
                path = f"{IMAGE_DIRECTORY}/{name}.{extension}"
                if image_exists(path):
                    return static(path)
    return static(DEFAULT_IMAGE)
