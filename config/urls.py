from django.contrib import admin
from django.urls import include, path, re_path
from django.views.generic import RedirectView

from users.views import avatar

from .common import health

urlpatterns = [
    path("health/", health),
    path("", RedirectView.as_view(pattern_name="projects:list")),
    re_path(
        r"^project/list/?$",
        RedirectView.as_view(pattern_name="projects:list", query_string=True),
    ),
    path("admin/", admin.site.urls),
    re_path(r"^media/avatars/(?P<key>[a-f0-9]{32})\.png$", avatar),
    path("users/", include("users.urls")),
    path("projects/", include("projects.urls")),
]
