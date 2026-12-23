from config.testing import TeamTest

from .models import Skill


class Skills(TeamTest):
    def test_suggestions_prefix_order_limit(self):
        for i in reversed(range(14)):
            Skill.objects.create(name=f"Py{i:02}")
        Skill.objects.create(name="Happy")
        for group in ("users", "projects"):
            result = self.client.get(f"/{group}/skills/?q=py").json()
            self.assertEqual(
                [x["name"] for x in result], [f"Py{i:02}" for i in range(10)]
            )

    def test_skill_lifecycle(self):
        self.as_owner()
        for prefix, item in [
            (self.url, self.project),
            (f"/users/{self.owner.pk}/", self.owner),
        ]:
            url = prefix + "skills/"
            result = self.client.post(
                url + "add", {"name": "Python"}, content_type="application/json"
            ).json()
            skill = Skill.objects.get(name="Python")
            self.assertEqual(
                result,
                {"skill_id": skill.pk, "created": item == self.project, "added": True},
            )
            duplicate = self.client.post(url + "add", {"name": "python"}).json()
            self.assertFalse(duplicate["created"] or duplicate["added"])
            remove = url + str(skill.pk) + "/remove/"
            self.assertEqual(self.client.post(remove).status_code, 200)
            self.assertEqual(self.client.post(remove).status_code, 404)
            self.assertTrue(Skill.objects.filter(pk=skill.pk).exists())
            self.assertTrue(
                self.client.post(url + "add", {"skill_id": skill.pk}).json()["added"]
            )

    def test_permissions(self):
        self.as_other()
        for prefix in (self.url, f"/users/{self.owner.pk}/"):
            self.assertEqual(
                self.client.post(prefix + "skills/add", {"name": "Vue"}).status_code,
                403,
            )
            self.assertEqual(
                self.client.post(prefix + "skills/1/remove/").status_code, 403
            )

    def test_bad_skill(self):
        self.as_owner()
        for data in ({}, {"skill_id": "x"}, {"name": " "}, {"name": "x" * 125}):
            self.assertEqual(
                self.client.post(self.url + "skills/add", data).status_code, 400
            )

    def test_exact_filters(self):
        skill = Skill.objects.create(name="Go")
        self.project.skills.add(skill)
        self.owner.skills.add(skill)
        for group, key in (("users", "participants"), ("projects", "projects")):
            for term, count in (("Go", 1), ("G", 0), ("go", 0)):
                response = self.client.get(f"/{group}/list/", {"skill": term})
                self.assertEqual(len(response.context[key]), count)

    def test_variants(self):
        self.as_owner()
        for variant in "123":
            with self.settings(VARIANT=variant):
                project = self.client.get(self.url)
                user = self.client.get(f"/users/{self.owner.pk}/")
                self.assertEqual(b"data-favorite" in project.content, variant == "1")
                self.assertEqual(b"data-add" in user.content, variant == "2")
                self.assertEqual(b"data-add" in project.content, variant == "3")
                self.assertEqual(
                    self.client.get("/projects/favorites/").status_code,
                    200 if variant == "1" else 404,
                )
