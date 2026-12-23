import json

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET, require_POST

from config.common import enabled
from projects.models import Project
from users.models import User

from .models import Skill


def resolve_skill(name):
    return Skill.objects.get_or_create(name__iexact=name, defaults={"name": name})


@require_GET
def suggestions(request):
    prefix = request.GET.get("q", "").strip()
    matches = Skill.objects.filter(name__istartswith=prefix).values("id", "name")[:10]
    return JsonResponse(list(matches), safe=False)


def get_target(request, pk, kind):
    is_project = kind == "projects"
    if not enabled(3 if is_project else 2):
        raise Http404
    model = Project if is_project else User
    target = get_object_or_404(model.objects.select_for_update(), pk=pk)
    owner_id = target.owner_id if is_project else target.pk
    if owner_id != request.user.pk:
        raise PermissionDenied
    return target


@login_required
@require_POST
@transaction.atomic
def add(request, pk, kind):
    target = get_target(request, pk, kind)
    try:
        data = (
            json.loads(request.body)
            if request.content_type == "application/json"
            else request.POST
        )
    except (ValueError, UnicodeDecodeError):
        data = None
    if not isinstance(data, dict):
        return JsonResponse({"error": "Некорректный запрос."}, status=400)
    value = data.get("skill_id")
    name = data.get("name", "")
    if value is not None:
        if not str(value).isascii() or not str(value).isdigit() or len(str(value)) > 18:
            return JsonResponse({"error": "Некорректный номер навыка."}, status=400)
        skill = get_object_or_404(Skill, pk=int(value))
        created = False
    elif (
        isinstance(name, str)
        and 0 < len(name.strip()) <= 124
        and not any(c in name for c in ",\x00\n\r")
    ):
        skill, created = resolve_skill(name.strip())
    else:
        return JsonResponse(
            {"error": "Введите название до 124 символов без запятых."}, status=400
        )
    added = not target.skills.filter(pk=skill.pk).exists()
    if added:
        target.skills.add(skill)
    return JsonResponse({"skill_id": skill.pk, "created": created, "added": added})


@login_required
@require_POST
@transaction.atomic
def remove(request, pk, skill_id, kind):
    target = get_target(request, pk, kind)
    skill = get_object_or_404(target.skills, pk=skill_id)
    target.skills.remove(skill)
    return JsonResponse({"status": "ok"})
