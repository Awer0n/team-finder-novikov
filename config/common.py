from django.conf import settings
from django.core.paginator import Paginator
from django.db import connection
from django.http import HttpResponse


def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return HttpResponse("ok", content_type="text/plain")


def enabled(number):
    return settings.VARIANT in ("all", str(number))


def features(request):
    return {
        "favorites_enabled": enabled(1),
        "user_skills": enabled(2),
        "project_skills": enabled(3),
    }


def page_context(request, queryset, key):
    page = Paginator(queryset, settings.PAGE_SIZE).get_page(request.GET.get("page"))
    return {
        key: page.object_list,
        "page_obj": page,
        "page_range": page.paginator.get_elided_page_range(page.number, on_each_side=1),
    }
