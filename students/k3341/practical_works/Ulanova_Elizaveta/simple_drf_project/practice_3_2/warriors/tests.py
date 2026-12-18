from django.core.management import call_command
from rest_framework.test import APITestCase

from .models import Profession, Skill, SkillOfWarrior, Warrior


class Practice32Tests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_warriors", verbosity=0)

    def test_seed_is_idempotent(self):
        call_command("seed_warriors", verbosity=0)
        self.assertEqual(Warrior.objects.count(), 3)
        self.assertEqual(SkillOfWarrior.objects.count(), 6)

    def test_skill_api_view_get_and_post(self):
        response = self.client.post("/api/skills/", {"title": "Django"})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(self.client.get("/api/skills/").data["Skills"]), 4)
        self.assertEqual(self.client.post("/api/skills/", {"title": ""}).status_code, 400)
        self.assertEqual(self.client.post("/api/skills/", [], format="json").status_code, 400)

    def test_nested_skill_api_view_input(self):
        self.assertEqual(
            self.client.post(
                "/api/skills/", {"skill": {"title": "Git"}}, format="json"
            ).status_code,
            201,
        )

    def test_profession_generic_and_api_view(self):
        self.assertEqual(
            self.client.post(
                "/api/professions/", {"title": "Тестировщик", "description": "Проверяет ПО"}
            ).status_code,
            201,
        )
        self.assertEqual(
            self.client.post(
                "/api/professions/create/",
                {"profession": {"title": "Администратор", "description": "Сопровождает системы"}},
                format="json",
            ).status_code,
            201,
        )
        self.assertEqual(len(self.client.get("/api/professions/").data), 4)

    def test_both_required_lists_contain_full_related_data(self):
        for url in ["/api/warriors/professions/", "/api/warriors/skills/"]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(len(response.data), 3)
                row = response.data[0]
                self.assertIn("description", row["profession"])
                self.assertIn("title", row["skill"][0])
                self.assertIn("level", row["skill_levels"][0])

    def test_detail_and_missing_id(self):
        warrior = Warrior.objects.first()
        response = self.client.get(f"/api/warriors/{warrior.pk}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["name"], warrior.name)
        self.assertEqual(self.client.get("/api/warriors/99999/").status_code, 404)

    def test_create_and_update_with_through_levels(self):
        skill = Skill.objects.first()
        prof = Profession.objects.first()
        response = self.client.post(
            "/api/warriors/",
            {
                "name": "Тестовый",
                "race": "s",
                "level": 1,
                "profession": prof.pk,
                "skills": [{"skill": skill.pk, "level": 5}],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        url = f"/api/warriors/{response.data['id']}/"
        self.assertEqual(self.client.patch(url, {"name": "Новое имя"}).status_code, 200)
        self.assertEqual(SkillOfWarrior.objects.get(warrior_id=response.data["id"]).level, 5)
        self.assertEqual(
            self.client.patch(
                url, {"skills": [{"skill": skill.pk, "level": 9}]}, format="json"
            ).status_code,
            200,
        )
        self.assertEqual(SkillOfWarrior.objects.get(warrior_id=response.data["id"]).level, 9)
        self.assertEqual(self.client.patch(url, {"skills": []}, format="json").status_code, 200)
        self.assertFalse(SkillOfWarrior.objects.filter(warrior_id=response.data["id"]).exists())

    def test_invalid_level_and_duplicate_skill_do_not_create_warrior(self):
        skill = Skill.objects.first()
        data = {"name": "Ошибка", "race": "s", "level": -1}
        self.assertEqual(self.client.post("/api/warriors/", data).status_code, 400)
        data.update(
            level=1, skills=[{"skill": skill.pk, "level": 1}, {"skill": skill.pk, "level": 2}]
        )
        self.assertEqual(self.client.post("/api/warriors/", data, format="json").status_code, 400)
        self.assertFalse(Warrior.objects.filter(name="Ошибка").exists())

    def test_full_update_and_delete(self):
        warrior = Warrior.objects.first()
        url = f"/api/warriors/{warrior.pk}/"
        response = self.client.put(
            url, {"name": "Изменённый", "race": "d", "level": 42, "profession": None}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertFalse(SkillOfWarrior.objects.filter(warrior_id=warrior.pk).exists())

    def test_nested_list_has_bounded_number_of_queries(self):
        with self.assertNumQueries(4):
            self.assertEqual(self.client.get("/api/warriors/professions/").status_code, 200)
