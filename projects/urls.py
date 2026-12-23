from django.urls import path

from skills.urls import skill_routes

from . import views

app_name = "projects"
urlpatterns = [
    path("list/", views.catalog, name="list"),
    path("list", views.catalog),
    path("favorites/", views.favorites, name="favorites"),
    path("create-project/", views.edit, name="create"),
    path("<int:pk>/", views.details, name="details"),
    path("<int:pk>/edit/", views.edit, name="edit"),
    path("<int:pk>/complete/", views.complete, name="complete"),
    path("<int:pk>/toggle-participate", views.participate, name="participate"),
    path("<int:pk>/toggle-participate/", views.participate),
    path("<int:pk>/toggle-favorite/", views.favorite, name="favorite"),
] + skill_routes(app_name)
