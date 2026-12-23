from django import forms

from .models import Project


class ProjectForm(forms.ModelForm):
    status = forms.ChoiceField(
        label="Статус", choices=[("open", "Открыт"), ("closed", "Закрыт")]
    )

    class Meta:
        model = Project
        fields = ("name", "description", "github_url", "status")
        widgets = {
            "description": forms.Textarea(
                attrs={
                    "rows": 6,
                    "placeholder": "Что вы создаёте и кто нужен в команду?",
                }
            )
        }
