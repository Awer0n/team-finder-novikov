from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.db import transaction
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from config.common import enabled, page_context
from projects.views import project_cards
from skills.models import Skill
from skills.views import resolve_skill

from .forms import EmailForm, LoginForm, ProfileForm, RegisterForm
from .models import User

FILTERS = {
    "favorites": ("Авторы избранных проектов", "owned_projects__interested_users"),
    "participating": (
        "Авторы проектов, в которых я участвую",
        "owned_projects__participants",
    ),
    "fans": ("Пользователи, которым нравятся мои проекты", "favorites__owner"),
    "participants": ("Участники моих проектов", "participated_projects__owner"),
}


@require_safe
def avatar(request, key):
    person = get_object_or_404(User.objects.only("avatar"), avatar=f"avatars/{key}.png")
    try:
        return FileResponse(person.avatar.open("rb"), content_type="image/png")
    except FileNotFoundError as error:
        raise Http404 from error


def participants(request):
    people = User.objects.filter(is_active=True).prefetch_related("skills")
    current = (
        request.GET.get("filter", "")
        if enabled(1) and request.user.is_authenticated
        else ""
    )
    if current in FILTERS:
        people = people.filter(**{FILTERS[current][1]: request.user}).distinct()
    skill = request.GET.get("skill", "") if enabled(2) else ""
    if skill:
        people = people.filter(skills__name=skill)
    query = request.GET.get("q", "").strip()
    if query:
        people = people.filter(Q(name__icontains=query) | Q(surname__icontains=query))
    return render(
        request,
        "users/participants.html",
        {
            **page_context(request, people, "participants"),
            "all_skills": Skill.objects.all(),
            "active_skill": skill,
            "q": query,
            "active_filter": current,
            "filters": FILTERS,
            "section": "people",
        },
    )


def details(request, pk):
    person = get_object_or_404(User, pk=pk, is_active=True)
    projects = project_cards(request).filter(owner=person)
    return render(
        request,
        "users/user-details.html",
        {
            "user": person,
            "is_owner": request.user.pk == person.pk,
            "section": "people",
            **page_context(request, projects, "projects"),
        },
    )


@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("projects:list")
    form = RegisterForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        form.save()
        messages.success(request, "Аккаунт создан. Войдите по почте и паролю.")
        return redirect("users:login")
    return render(request, "users/register.html", {"form": form})


@require_http_methods(["GET", "POST"])
def sign_in(request):
    if request.user.is_authenticated:
        return redirect("projects:list")
    form = LoginForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        login(request, form.user)
        return redirect("projects:list")
    return render(request, "users/login.html", {"form": form})


@require_http_methods(["GET", "POST"])
def sign_out(request):
    logout(request)
    return redirect("projects:list")


@login_required
@transaction.atomic
def edit(request):
    person = (
        User.objects.select_for_update().get(pk=request.user.pk)
        if request.method == "POST"
        else request.user
    )
    form = ProfileForm(
        request.POST if request.method == "POST" else None,
        request.FILES,
        instance=person,
    )
    if form.is_valid():
        form.save()
        if enabled(2) and "skill_names" in request.POST:
            person.skills.set(
                [resolve_skill(name)[0] for name in form.cleaned_data["skill_names"]]
            )
        return redirect("users:details", pk=person.pk)
    return render(
        request,
        "users/edit_profile.html",
        {"form": form, "skills": Skill.objects.all()},
    )


@login_required
def password(request):
    form = PasswordChangeForm(
        request.user, request.POST if request.method == "POST" else None
    )
    if form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        messages.success(request, "Пароль изменён.")
        return redirect("users:details", pk=user.pk)
    return render(request, "users/change_password.html", {"form": form})


@login_required
@require_http_methods(["GET", "POST"])
def change_email(request):
    data = request.POST if request.method == "POST" else None
    form = EmailForm(data, instance=request.user)
    if form.is_valid():
        form.instance.save(update_fields=["email"])
        messages.success(request, "Почта обновлена. Используйте её для следующего входа.")
        return redirect("users:details", pk=request.user.pk)
    return render(request, "users/change_email.html", {"form": form})
