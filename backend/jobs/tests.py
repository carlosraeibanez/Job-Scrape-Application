from unittest.mock import MagicMock, patch
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Company, JobPosting
from .scraper import classify_category, is_early_career, is_relevant_role, scrape_company


class ScraperLogicTests(TestCase):
    def test_role_relevance_and_classification(self):
        self.assertTrue(is_relevant_role("Software Engineering Intern - Summer 2027"))
        self.assertTrue(is_relevant_role("Telemetry Data Science Co-Op"))
        self.assertTrue(is_relevant_role("Cybersecurity Analyst"))
        self.assertTrue(is_relevant_role("IT Support Specialist"))
        self.assertFalse(is_relevant_role("Executive Chef"))

        self.assertEqual(classify_category("Cybersecurity Intern"), JobPosting.Category.CYBER)
        self.assertEqual(classify_category("Data Science & Math Intern"), JobPosting.Category.DATA)
        self.assertEqual(classify_category("IT Systems Administrator"), JobPosting.Category.IT)
        self.assertEqual(classify_category("Software Engineer - Telemetry"), JobPosting.Category.SOFTWARE)

        self.assertTrue(is_early_career("Spring 2027 Software Intern"))
        self.assertFalse(is_early_career("Principal Embedded Engineer"))

    @patch("jobs.scraper._client")
    def test_scrape_greenhouse_creates_jobs(self, mock_client_factory):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            "jobs": [
                {
                    "title": "Software Engineer Intern (Spring 2027)",
                    "absolute_url": "https://boards.greenhouse.io/acme/jobs/1",
                    "location": {"name": "Indianapolis, IN"},
                    "updated_at": "2026-12-15T10:30:00Z",
                },
                {
                    "title": "Hospitality Coordinator",
                    "absolute_url": "https://boards.greenhouse.io/acme/jobs/2",
                    "location": {"name": "Charlotte, NC"},
                },
            ]
        }
        mock_resp.raise_for_status.return_value = None

        mock_client = MagicMock()
        mock_client.__enter__.return_value = mock_client
        mock_client.get.return_value = mock_resp
        mock_client_factory.return_value = mock_client

        company = Company.objects.create(
            name="Acme Racing",
            website_url="https://acmeracing.example.com",
            ats_type=Company.ATSType.GREENHOUSE,
            ats_identifier="acme",
            is_racing=True,
        )

        result = scrape_company(company)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["matched"], 1)
        self.assertEqual(result["created"], 1)

        job = JobPosting.objects.get(company=company)
        self.assertEqual(job.company_name, "Acme Racing")
        self.assertEqual(job.status, JobPosting.Status.APPLY)
        self.assertTrue(job.is_racing)
        self.assertTrue(job.is_intern_or_new_grad)
        self.assertIsNotNone(job.posted_at)
        self.assertEqual(job.posted_at.strftime("%Y-%m-%d"), "2026-12-15")


class JobApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_create_filter_and_transition_job_status(self):
        resp = self.client.post(
            "/api/jobs/",
            {
                "company_name": "Andretti Global",
                "role": "Telemetry Software Intern",
                "apply_url": "https://www.andrettiglobal.com/careers/123",
                "status": "apply",
                "is_racing": True,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 201)
        job_id = resp.data["id"]

        # Filter by apply
        apply_list = self.client.get("/api/jobs/?status=apply")
        self.assertEqual(apply_list.status_code, 200)
        self.assertEqual(len(apply_list.data), 1)

        # Move to in_progress
        patch_resp = self.client.patch(
            f"/api/jobs/{job_id}/",
            {"status": "in_progress"},
            format="json",
        )
        self.assertEqual(patch_resp.status_code, 200)
        self.assertEqual(patch_resp.data["status"], "in_progress")

        # Move to done
        done_resp = self.client.patch(
            f"/api/jobs/{job_id}/",
            {"status": "done"},
            format="json",
        )
        self.assertEqual(done_resp.status_code, 200)
        self.assertEqual(done_resp.data["status"], "done")

        summary = self.client.get("/api/jobs/summary/")
        self.assertEqual(summary.data["counts"], {"apply": 0, "in_progress": 0, "done": 1})

    def test_seed_companies_endpoint(self):
        resp = self.client.post("/api/companies/seed/")
        self.assertEqual(resp.status_code, 200)
        self.assertGreater(resp.data["seeded"], 0)
        self.assertGreater(resp.data["total"], 10)

    @patch("jobs.views.discover_web_jobs")
    def test_discover_web_endpoint(self, mock_discover):
        mock_discover.return_value = {
            "sources": ["Summer2027-Internships"],
            "matched": 5,
            "checked": 5,
            "created": 5,
            "racing_created": 1,
            "errors": [],
        }
        resp = self.client.post("/api/jobs/discover_web/", {"mode": "internships", "limit": 50}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["created"], 5)
        mock_discover.assert_called_once_with(mode="internships", limit=50)

    def test_sort_newest_and_oldest(self):
        JobPosting.objects.create(
            company_name="Older Co",
            role="SWE Intern",
            apply_url="https://example.com/old",
            posted_at="2026-10-01T12:00:00Z",
        )
        JobPosting.objects.create(
            company_name="Newer Co",
            role="Data Intern",
            apply_url="https://example.com/new",
            posted_at="2026-12-20T12:00:00Z",
        )

        newest = self.client.get("/api/jobs/?status=apply&sort=newest").data
        self.assertEqual([j["company_name"] for j in newest], ["Newer Co", "Older Co"])

        oldest = self.client.get("/api/jobs/?status=apply&sort=oldest").data
        self.assertEqual([j["company_name"] for j in oldest], ["Older Co", "Newer Co"])

    def test_filter_multiple_cities(self):
        JobPosting.objects.create(
            company_name="Indy Team",
            role="SWE Intern",
            location="Indianapolis, IN",
            apply_url="https://example.com/indy",
        )
        JobPosting.objects.create(
            company_name="NC Team",
            role="Data Intern",
            location="Charlotte, NC",
            apply_url="https://example.com/nc",
        )
        JobPosting.objects.create(
            company_name="NY Team",
            role="IT Intern",
            location="New York, NY",
            apply_url="https://example.com/ny",
        )

        resp = self.client.get("/api/jobs/?status=apply&cities=Indianapolis, Charlotte")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(
            {j["company_name"] for j in resp.data},
            {"Indy Team", "NC Team"},
        )
