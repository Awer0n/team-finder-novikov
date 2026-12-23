from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from config.common import enabled, page_context
from skills.models import Skill

from .forms import ProjectForm
from .models import Project


def project_cards(request):
    projects = Project.objects.select_related("owner").prefetch_related("skills")
    if request.user.is_authenticated and enabled(1):
        projects = projects.annotate(
            favorited=Exists(request.user.favorites.filter(pk=OuterRef("pk")))
        )
    return projects


def catalog(request, favorites=False):
    projects = project_cards(request)
    if favorites:
        projects = projects.filter(interested_users=request.user)
    skill = request.GET.get("skill", "") if enabled(3) else ""
    if skill:
        projects = projects.filter(skills__name=skill)
    query = request.GET.get("q", "").strip()
    if query:
        projects = projects.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )
    template = "favorite_projects" if favorites else "project_list"
    return render(
        request,
        f"projects/{template}.html",
        {
            **page_context(request, projects, "projects"),
            "all_skills": Skill.objects.all(),
            "active_skill": skill,
            "q": query,
            "section": "favorites" if favorites else "projects",
        },
    )


@login_required
def favorites(request):
    if not enabled(1):
        raise Http404
    return catalog(request, favorites=True)


def details(request, pk):
    project = get_object_or_404(project_cards(request), pk=pk)
    return render(
        request,
        "projects/project-details.html",
        {
            "project": project,
            "section": "projects",
            "is_owner": project.owner_id == request.user.pk,
            "joined": request.user.is_authenticated
            and project.participants.filter(pk=request.user.pk).exists(),
        },
    )


def require_owner(project, user):
    if project.owner_id != user.pk:
        raise PermissionDenied


@login_required
@transaction.atomic
def edit(request, pk=None):
    project = None
    if pk is not None:
        project = get_object_or_404(Project.objects.select_for_update(), pk=pk)
        require_owner(project, request.user)
    form = ProjectForm(
        request.POST if request.method == "POST" else None, instance=project
    )
    if form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        project.participants.add(request.user)
        return redirect("projects:details", pk=project.pk)
    return render(
        request,
        "projects/create-project.html",
        {"form": form, "is_edit": pk is not None},
    )


@login_required
@require_POST
@transaction.atomic
def complete(request, pk):
    project = get_object_or_404(Project.objects.select_for_update(), pk=pk)
    require_owner(project, request.user)
    if project.status != Project.Status.OPEN:
        return JsonResponse({"error": "Проект уже закрыт."}, status=409)
    project.status = Project.Status.CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok", "project_status": project.status})


@login_required
@require_POST
@transaction.atomic
def participate(request, pk):
    project = get_object_or_404(Project.objects.select_for_update(), pk=pk)
    if project.owner_id == request.user.pk:
        raise PermissionDenied
    joined = project.participants.filter(pk=request.user.pk).exists()
    if joined:
        project.participants.remove(request.user)
    elif project.status == Project.Status.OPEN:
        project.participants.add(request.user)
    else:
        return JsonResponse({"error": "Набор завершён."}, status=409)
    return JsonResponse({"status": "ok", "participating": not joined})


@login_required
@require_POST
@transaction.atomic
def favorite(request, pk):
    if not enabled(1):
        raise Http404
    project = get_object_or_404(Project.objects.select_for_update(), pk=pk)
    items = request.user.favorites
    saved = items.filter(pk=pk).exists()
    if saved:
        items.remove(project)
    else:
        items.add(project)
    return JsonResponse({"status": "ok", "favorited": not saved})
