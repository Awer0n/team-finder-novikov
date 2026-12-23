from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from config.testing import PASSWORD, TeamTest

from .models import User


class Accounts(TeamTest):
    def test_avatar_url(self):
        response = self.client.get(self.owner.avatar.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertTrue(b"".join(response.streaming_content).startswith(b"\x89PNG"))
        self.assertEqual(self.client.get("/media/avatars/invalid.png").status_code, 404)

    def test_registration_login_logout(self):
        data = {
            "email": "New@example.com",
            "name": "Вера",
            "surname": "Романова",
            "password": PASSWORD,
        }
        self.assertRedirects(
            self.client.post("/users/register/", data), "/users/login/"
        )
        user = User.objects.get(email="new@example.com")
        self.assertTrue(user.check_password(PASSWORD))
        self.assertNotEqual(user.password, PASSWORD)
        with Image.open(user.avatar) as avatar:
            self.assertGreater(len(avatar.getcolors(1000)), 1)
        self.assertRedirects(self.client.post("/users/login/", data), "/projects/list/")
        self.assertRedirects(self.client.get("/users/logout/"), "/projects/list/")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_required_fields_and_duplicate_email(self):
        form = self.client.post("/users/register/").context["form"]
        self.assertEqual(set(form.errors), {"email", "name", "surname", "password"})
        data = {
            "email": "TEST@EXAMPLE.COM",
            "name": "Маня",
            "surname": "О",
            "password": PASSWORD,
        }
        self.assertIn(
            "email", self.client.post("/users/register/", data).context["form"].errors
        )

    def test_invalid_login_and_block(self):
        for active, pw in [(True, "incorrect"), (False, PASSWORD)]:
            User.objects.filter(pk=self.other.pk).update(is_active=active)
            result = self.client.post(
                "/users/login/", {"email": self.other.email, "password": pw}
            )
            self.assertContains(result, "Неверный имейл или пароль")

    def test_password_change_keeps_session(self):
        self.as_owner()
        new = "Charger*27Coffee"
        payload = {"old_password": PASSWORD, "new_password1": new, "new_password2": new}
        response = self.client.post("/users/change-password/", payload)
        self.assertRedirects(response, f"/users/{self.owner.pk}/")
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.check_password(new))
        self.assertIn("_auth_user_id", self.client.session)

    def test_profile_and_avatar_update(self):
        self.as_owner()
        buffer = BytesIO()
        Image.new("RGB", (80, 100), "green").save(buffer, format="JPEG")
        data = {
            "name": "Пётр",
            "surname": "Титов",
            "phone": "89123456789",
            "github_url": "https://github.com/octocat",
            "avatar": SimpleUploadedFile(
                "face.jpg", buffer.getvalue(), content_type="image/jpeg"
            ),
            "skill_names": "Python, Django, python",
        }
        self.assertRedirects(
            self.client.post("/users/edit-profile/", data), f"/users/{self.owner.pk}/"
        )
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.name, "Пётр")
        self.assertEqual(self.owner.skills.count(), 2)
        self.assertEqual(self.owner.phone, "+79123456789")
        self.assertEqual(self.owner.email, "test@example.com")
        with Image.open(self.owner.avatar) as image:
            self.assertEqual(image.size, (384, 384))

    def test_phone_uniqueness_and_validation(self):
        self.as_other()
        self.owner.phone = "89991112233"
        self.owner.save()
        for phone in (
            "+79991112233",
            "89991112233",
            "09991112233",
            "8 9991112233",
            "8abcdef1234",
            "123",
            "",
        ):
            with self.subTest(phone=phone):
                result = self.client.post(
                    "/users/edit-profile/",
                    {"name": "И", "surname": "П", "phone": phone},
                )
                self.assertIn("phone", result.context["form"].errors)

    def test_bad_profile_links(self):
        self.as_other()
        for url in (
            "https://github.com.evil.com/user",
            "https://github.com@evil.com/",
            "ftp://github.com",
            "https://gitlab.com",
        ):
            data = {
                "name": "Анна",
                "surname": "Ким",
                "github_url": url,
                "phone": "+79991112233",
            }
            self.assertIn(
                "github_url",
                self.client.post("/users/edit-profile/", data).context["form"].errors,
            )

    def test_admin_pages_and_create_user(self):
        admin = User.objects.create_superuser(
            "admin@example.com", PASSWORD, name="Админ", surname="Сайта"
        )
        self.client.force_login(admin)
        for link in (
            "",
            "users/user/add/",
            f"users/user/{self.owner.pk}/change/",
            f"users/user/{self.owner.pk}/password/",
            f"projects/project/{self.project.pk}/change/",
        ):
            self.assertEqual(self.client.get("/admin/" + link).status_code, 200)
        result = self.client.post(
            "/admin/users/user/add/",
            {
                "name": "Марк",
                "surname": "Ким",
                "email": "mk@example.com",
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
        )
        self.assertEqual(result.status_code, 302)
        self.assertTrue(
            User.objects.get(email="mk@example.com").check_password(PASSWORD)
        )

    def test_public_profile_has_no_management(self):
        response = self.client.get(f"/users/{self.owner.pk}/")
        self.assertEqual(response.context["user"], self.owner)
        self.assertContains(response, self.project.name)
        self.assertNotContains(response, "Редактировать профиль")
        self.assertNotContains(response, "data-add")

    def test_people_pagination(self):
        for i in range(12):
            User.objects.create_user(f"u{i}@example.org", name="Ира", surname="Синица")
        result = self.client.get("/users/list/")
        self.assertEqual(len(result.context["participants"]), 12)
        self.assertEqual(result.context["participants"][0].email, "u11@example.org")
        self.assertEqual(
            len(self.client.get("/users/list/?page=2").context["participants"]), 2
        )

    def test_four_relations(self):
        self.owner.favorites.add(self.project)
        self.other.favorites.add(self.project)
        self.project.participants.add(self.other)
        self.as_owner()
        for key, expected in [
            ("favorites", [self.owner]),
            ("participating", [self.owner]),
            ("fans", [self.other, self.owner]),
            ("participants", [self.other, self.owner]),
        ]:
            result = self.client.get("/users/list/", {"filter": key})
            self.assertEqual(list(result.context["participants"]), expected)
        self.client.logout()
        self.assertEqual(
            len(
                self.client.get("/users/list/?filter=favorites").context["participants"]
            ),
            2,
        )


class EmailChangeTests(TeamTest):
    def test_change_and_login_without_phone(self):
        self.as_owner()
        self.assertContains(self.client.get("/users/change-email/"), self.owner.email)
        data = {"email": "novikov@example.com"}
        result = self.client.post("/users/change-email/", data)
        self.assertRedirects(result, f"/users/{self.owner.pk}/")
        self.client.logout()
        data["password"] = PASSWORD
        self.assertRedirects(self.client.post("/users/login/", data), "/projects/list/")
        self.assertEqual(self.client.session["_auth_user_id"], str(self.owner.pk))

    def test_reject_duplicate(self):
        self.as_owner()
        result = self.client.post("/users/change-email/", {"email": self.other.email.upper()})
        self.assertContains(result, "Эта почта уже используется.")

    def test_anonymous(self):
        result = self.client.post("/users/change-email/", {"email": "x@example.org"})
        self.assertTrue(result.url.startswith("/users/login/"))
