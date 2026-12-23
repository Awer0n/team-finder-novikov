from django.urls import path

from . import views


def skill_routes(kind):
    options = {"kind": kind}
    return [
        path("skills/", views.suggestions, name="suggest"),
        path("<int:pk>/skills/add", views.add, options, name="add_skill"),
        path("<int:pk>/skills/add/", views.add, options),
        path(
            "<int:pk>/skills/<int:skill_id>/remove/",
            views.remove,
            options,
            name="remove_skill",
        ),
    ]
