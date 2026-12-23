from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import AdminChangeForm, AdminCreateForm
from .models import User


@admin.register(User)
class AccountAdmin(UserAdmin):
    form = AdminChangeForm
    add_form = AdminCreateForm
    ordering = ("-id",)
    list_display = ("email", "name", "surname", "is_active", "is_staff")
    search_fields = ("email", "name", "surname", "phone")
    filter_horizontal = ("groups", "user_permissions", "skills", "favorites")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            "Профиль",
            {
                "fields": (
                    "name",
                    "surname",
                    "phone",
                    "avatar",
                    "about",
                    "github_url",
                    "skills",
                    "favorites",
                )
            },
        ),
        (
            "Права",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
    )
    add_fieldsets = (
        (None, {"fields": ("email", "name", "surname", "password1", "password2")}),
    )
