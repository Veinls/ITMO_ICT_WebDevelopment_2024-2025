from django.contrib.staticfiles.storage import staticfiles_storage
from django.middleware.csrf import get_token
from django.urls import reverse
from jinja2 import Environment


def environment(**options):
    env = Environment(**options)
    env.globals.update(
        static=staticfiles_storage.url,
        url=reverse,
        csrf_token=get_token,
        expedition_photos={
            1: "mountain-pass",
            2: "mountain-pass",
            3: "glacier",
            4: "ascent",
            5: "high-camp",
        },
    )
    return env
