from django.urls import path

from skills.urls import skill_routes

from . import views

app_name = "users"
urlpatterns = [
    path("list/", views.participants, name="list"),
    path("list", views.participants),
    path("register/", views.register, name="register"),
    path("login/", views.sign_in, name="login"),
    path("logout/", views.sign_out, name="logout"),
    path("edit-profile/", views.edit, name="edit"),
    path("change-email/", views.change_email, name="email"),
    path("change-password/", views.password, name="password"),
    path("<int:pk>/", views.details, name="details"),
] + skill_routes(app_name)
