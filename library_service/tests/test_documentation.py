from django.test import TestCase
from django.urls import reverse


class DocumentationTests(TestCase):
    def test_home_page_opens_swagger(self):
        response = self.client.get(reverse("home"), follow=True)

        self.assertContains(response, "Library Service API")

    def test_schema_describes_endpoints(self):
        schema = self.client.get(
            reverse("schema"), headers={"Accept": "application/json"}
        ).json()

        self.assertIn("/api/borrowings/{id}/return/", schema["paths"])

        parameters = schema["paths"]["/api/borrowings/"]["get"]["parameters"]
        self.assertEqual(
            {parameter["name"] for parameter in parameters},
            {"page", "user_id", "is_active"},
        )

    def test_schema_uses_the_custom_jwt_header(self):
        schema = self.client.get(
            reverse("schema"), headers={"Accept": "application/json"}
        ).json()

        self.assertEqual(
            schema["components"]["securitySchemes"]["jwtAuth"]["name"],
            "Authorize",
        )
