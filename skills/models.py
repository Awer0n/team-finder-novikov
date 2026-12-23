from django.db import models
from django.db.models.functions import Lower


class Skill(models.Model):
    name = models.CharField("Навык", max_length=124, unique=True)

    class Meta:
        ordering = [Lower("name"), "pk"]
        verbose_name = "навык"
        verbose_name_plural = "навыки"
        constraints = [
            models.UniqueConstraint(Lower("name"), name="unique_lower_skill")
        ]

    def __str__(self):
        return self.name
