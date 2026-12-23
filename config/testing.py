from django.test import TestCase, override_settings

from projects.models import Project
from users.models import User

PASSWORD = "Coffee-Lab-427"


@override_settings(
    VARIANT="all",
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    },
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    SECURE_SSL_REDIRECT=False,
)
class TeamTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            "test@example.com", PASSWORD, name="Лев", surname="Иванов"
        )
        cls.other = User.objects.create_user(
            "friend@example.com", PASSWORD, name="Анна", surname="Ким"
        )
        cls.project = Project.objects.create(owner=cls.owner, name="Путеводитель")
        cls.project.participants.add(cls.owner)
        cls.url = f"/projects/{cls.project.pk}/"

    def as_owner(self):
        self.client.force_login(self.owner)

    def as_other(self):
        self.client.force_login(self.other)
