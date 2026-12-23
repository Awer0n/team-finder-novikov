from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Lower

from config.validators import validate_github

from .avatars import avatar_file, avatar_path


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("Укажите почту")
        user = self.model(email=self.normalize_email(email), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        if not extra["is_superuser"] or not extra["is_staff"]:
            raise ValueError("Для администратора нужны права is_superuser и is_staff.")
        return self.create_user(email, password, **extra)


def normalize_phone(value):
    if not value:
        return None
    return "+7" + value[1:] if value.startswith("8") else value


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("Электронная почта", unique=True)
    name = models.CharField("Имя", max_length=124)
    surname = models.CharField("Фамилия", max_length=124)
    avatar = models.ImageField("Аватар", upload_to=avatar_path, blank=True)
    phone = models.CharField(
        "Телефон",
        max_length=12,
        unique=True,
        null=True,
        blank=True,
        validators=[
            RegexValidator(
                r"^(?:8|\+7)[0-9]{10}\Z",
                "Формат телефона: 8XXXXXXXXXX или +7XXXXXXXXXX.",
            )
        ],
    )
    github_url = models.URLField(
        "Ссылка на GitHub", blank=True, validators=[validate_github]
    )
    about = models.TextField("О себе", max_length=256, blank=True)
    is_active = models.BooleanField("Активен", default=True)
    is_staff = models.BooleanField("Доступ к админке", default=False)
    favorites = models.ManyToManyField(
        "projects.Project",
        related_name="interested_users",
        blank=True,
        verbose_name="Избранное",
    )
    skills = models.ManyToManyField(
        "skills.Skill", related_name="users", blank=True, verbose_name="Навыки"
    )
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]
    objects = UserManager()

    class Meta:
        ordering = ["-id"]
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"
        constraints = [
            models.UniqueConstraint(Lower("email"), name="unique_lower_email"),
            models.CheckConstraint(
                condition=models.Q(phone__isnull=True)
                | models.Q(phone__regex=r"^\+7[0-9]{10}$"),
                name="canonical_phone",
            ),
        ]

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        self.phone = normalize_phone(self.phone)
        if not self.avatar or not self.avatar._committed:
            self.avatar = avatar_file(self)
        super().save(*args, **kwargs)

    def get_full_name(self):
        return f"{self.name} {self.surname}".strip()

    def __str__(self):
        return self.get_full_name() or self.email
