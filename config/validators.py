from urllib.parse import urlsplit

from django.core.exceptions import ValidationError


def validate_github(value):
    try:
        url = urlsplit(value)
        valid = (
            url.scheme in ("https", "http")
            and url.hostname in ("github.com", "www.github.com")
            and not url.username
            and not url.password
            and url.port is None
            and "\\" not in value
        )
    except ValueError:
        valid = False
    if not valid:
        raise ValidationError(
            "Укажите ссылку на github.com, например https://github.com/octocat."
        )
