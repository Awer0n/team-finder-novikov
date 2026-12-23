from django.core.management import call_command
from django.test import Client, override_settings

from config.testing import TeamTest
from users.models import User

from .models import Project


class Projects(TeamTest):
    def test_public_catalog(self):
        self.assertRedirects(self.client.get("/"), "/projects/list/")
        for path in (
            "/projects/list/",
            "/projects/list",
            "/project/list/",
            "/project/list",
        ):
            self.assertContains(self.client.get(path, follow=True), self.project.name)
        self.assertNotContains(self.client.get(self.url), "data-favorite")

    def test_project_pagination(self):
        Project.objects.bulk_create(
            [Project(owner=self.owner, name=f"Sample{i}") for i in range(12)]
        )
        result = self.client.get("/projects/list/")
        self.assertEqual(len(result.context["projects"]), 12)
        self.assertEqual(result.context["projects"][0].name, "Sample11")
        self.assertEqual(
            list(self.client.get("/projects/list/?page=2").context["projects"]),
            [self.project],
        )

    def test_create_and_update(self):
        self.as_other()
        path = "/projects/create-project/"
        self.assertFalse(self.client.get(path).context["is_edit"])
        response = self.client.post(
            path, {"name": "Новый", "status": "open", "owner": self.owner.pk}
        )
        project = Project.objects.get(name="Новый")
        self.assertRedirects(response, f"/projects/{project.pk}/")
        self.assertEqual(project.owner, self.other)
        self.assertIn(self.other, project.participants.all())
        edit = f"/projects/{project.pk}/edit/"
        self.assertTrue(self.client.get(edit).context["is_edit"])
        self.assertEqual(
            self.client.post(edit, {"name": "Другой", "status": "closed"}).status_code,
            302,
        )
        project.refresh_from_db()
        self.assertEqual((project.name, project.status), ("Другой", "closed"))

    def test_invalid_project(self):
        self.as_owner()
        result = self.client.post(
            self.url + "edit/",
            {"name": "", "status": "deleted", "github_url": "https://example.org"},
        )
        self.assertEqual(
            set(result.context["form"].errors), {"name", "status", "github_url"}
        )

    def test_guest_private_routes(self):
        for path in (
            "/users/edit-profile/",
            "/users/change-password/",
            "/projects/favorites/",
            "/projects/create-project/",
            self.url + "edit/",
        ):
            self.assertTrue(self.client.get(path).url.startswith("/users/login/"))
        for path in (
            "complete/",
            "toggle-favorite/",
            "toggle-participate",
            "skills/add",
        ):
            self.assertTrue(
                self.client.post(self.url + path).url.startswith("/users/login/")
            )

    def test_edit_and_complete_only_owner(self):
        self.as_other()
        for action in ("edit/", "complete/"):
            self.assertEqual(self.client.post(self.url + action).status_code, 403)
        self.as_owner()
        self.assertEqual(
            self.client.post(self.url + "complete/").json(),
            {"status": "ok", "project_status": "closed"},
        )
        self.assertEqual(self.client.post(self.url + "complete/").status_code, 409)
        self.as_other()
        self.assertEqual(
            self.client.post(self.url + "toggle-participate").status_code, 409
        )

    def test_participation_toggle(self):
        self.as_other()
        for state in (True, False):
            self.assertEqual(
                self.client.post(self.url + "toggle-participate").json()[
                    "participating"
                ],
                state,
            )
            self.assertEqual(self.other in self.project.participants.all(), state)
        self.as_owner()
        self.assertEqual(
            self.client.post(self.url + "toggle-participate").status_code, 403
        )

    def test_favorite_is_private(self):
        self.as_other()
        path = self.url + "toggle-favorite/"
        self.assertEqual(
            self.client.post(path).json(), {"status": "ok", "favorited": True}
        )
        self.assertContains(self.client.get("/projects/favorites/"), self.project.name)
        self.as_owner()
        self.assertNotContains(
            self.client.get("/projects/favorites/"), self.project.name
        )
        self.as_other()
        self.assertFalse(self.client.post(path).json()["favorited"])

    def test_post_and_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        for action in (
            "toggle-favorite/",
            "toggle-participate",
            "complete/",
            "skills/add",
        ):
            self.assertEqual(client.get(self.url + action).status_code, 405)
            self.assertEqual(client.post(self.url + action).status_code, 403)

    @override_settings(DEBUG=True)
    def test_demo_can_run_twice(self):
        for _ in range(2):
            call_command("seed_demo")
        people = User.objects.exclude(pk__in=[self.owner.pk, self.other.pk])
        self.assertEqual(people.count(), 6)
        self.assertEqual(Project.objects.count(), 16)
        self.assertTrue(all(person.owned_projects.exists() for person in people))
