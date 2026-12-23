from django.conf import settings
from django.db import models

from config.validators import validate_github


class Project(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"

    name = models.CharField("Название проекта", max_length=200)
    description = models.TextField("Описание проекта", blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="owned_projects",
        verbose_name="Автор",
    )
    created_at = models.DateTimeField(
        "Дата публикации", auto_now_add=True, db_index=True
    )
    github_url = models.URLField(
        "Ссылка на GitHub", blank=True, validators=[validate_github]
    )
    status = models.CharField(
        "Статус", max_length=6, choices=Status.choices, default=Status.OPEN
    )
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="participated_projects",
        blank=True,
        verbose_name="Участники",
    )
    skills = models.ManyToManyField(
        "skills.Skill",
        related_name="projects",
        blank=True,
        verbose_name="Необходимые навыки",
    )

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = "проект"
        verbose_name_plural = "проекты"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=["open", "closed"]),
                name="valid_project_status",
            )
        ]

    def __str__(self):
        return self.name
