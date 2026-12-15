from datetime import date

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import ClaimRequest, ItemReport

User = get_user_model()


class AdminDashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username="admin", password="test-password", is_staff=True
        )
        cls.member = User.objects.create_user(
            username="member",
            password="test-password",
            first_name="Member",
            last_name="Person",
        )
        cls.other_member = User.objects.create_user(
            username="other", password="test-password", email="other@example.com"
        )
        cls.lost_report = ItemReport.objects.create(
            title="Blue backpack",
            item_type=ItemReport.LOST,
            category="Bags",
            description="A blue backpack with a small silver keychain.",
            location="Central Park",
            event_date=date.today(),
            contact_email="member@example.com",
            reported_by=cls.member,
        )
        cls.found_report = ItemReport.objects.create(
            title="Found keys",
            item_type=ItemReport.FOUND,
            category="Accessories",
            description="A set of keys found by the main entrance.",
            location="Main entrance",
            event_date=date.today(),
            contact_email="member@example.com",
            reported_by=cls.member,
        )
        cls.pending_claim = ClaimRequest.objects.create(
            item=cls.lost_report,
            claimant=cls.other_member,
            message="The keychain has my initials on the back.",
        )

    def test_dashboard_access_and_live_database_totals(self):
        response = self.client.get(reverse("admin_dashboard"))
        self.assertRedirects(
            response, f"{reverse('login')}?next={reverse('admin_dashboard')}"
        )
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(reverse("admin_dashboard")).status_code, 403)

        self.client.force_login(self.admin)
        response = self.client.get(reverse("admin_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_users"], 3)
        self.assertEqual(response.context["total_lost"], 1)
        self.assertEqual(response.context["total_found"], 1)
        self.assertEqual(response.context["total_claims"], 1)
        self.assertEqual(response.context["pending_claims"], 1)
        self.assertEqual(response.context["returned_items"], 0)

        User.objects.create_user(username="new-member", password="test-password")
        stats = self.client.get(reverse("admin_dashboard_stats"))
        self.assertEqual(stats.status_code, 200)
        self.assertEqual(stats.json()["total_users"], 4)

    def test_reports_search_filter_edit_status_and_delete(self):
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("admin_reports"),
            {"q": "blue", "type": "LOST", "category": "Bags", "status": "OPEN"},
        )
        self.assertEqual(list(response.context["reports"]), [self.lost_report])

        response = self.client.post(
            reverse("admin_report_status", args=[self.lost_report.pk]),
            {"status": ItemReport.RETURNED},
        )
        self.assertRedirects(response, reverse("admin_reports"))
        self.lost_report.refresh_from_db()
        self.assertEqual(self.lost_report.status, ItemReport.RETURNED)

        response = self.client.post(
            reverse("admin_report_edit", args=[self.lost_report.pk]),
            {
                "title": "Blue backpack updated",
                "item_type": ItemReport.LOST,
                "category": "Bags",
                "description": "A blue backpack with a small silver keychain.",
                "location": "Central Park",
                "event_date": date.today().isoformat(),
                "contact_email": "member@example.com",
            },
        )
        self.assertRedirects(
            response, reverse("admin_report_detail", args=[self.lost_report.pk])
        )
        self.lost_report.refresh_from_db()
        self.assertEqual(self.lost_report.title, "Blue backpack updated")

        confirm_url = reverse("admin_report_delete", args=[self.found_report.pk])
        self.assertEqual(self.client.get(confirm_url).status_code, 200)
        self.assertRedirects(self.client.post(confirm_url), reverse("admin_reports"))
        self.assertFalse(ItemReport.objects.filter(pk=self.found_report.pk).exists())

    def test_claim_approval_rejection_and_review_guard(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("admin_claims"), {"status": "PENDING"})
        self.assertEqual(list(response.context["claims"]), [self.pending_claim])
        confirm_url = reverse(
            "admin_claim_decision", args=[self.pending_claim.pk, "approve"]
        )
        self.assertEqual(self.client.get(confirm_url).status_code, 200)
        self.assertRedirects(self.client.post(confirm_url), reverse("admin_claim_detail", args=[self.pending_claim.pk]))
        self.pending_claim.refresh_from_db()
        self.lost_report.refresh_from_db()
        self.assertEqual(self.pending_claim.status, ClaimRequest.APPROVED)
        self.assertEqual(self.lost_report.status, ItemReport.CLAIMED)

        self.client.post(confirm_url)
        self.pending_claim.refresh_from_db()
        self.assertEqual(self.pending_claim.status, ClaimRequest.APPROVED)
        self.client.post(
            reverse("claim_decision", args=[self.pending_claim.pk, "reject"])
        )
        self.pending_claim.refresh_from_db()
        self.assertEqual(self.pending_claim.status, ClaimRequest.APPROVED)
        response = self.client.get(reverse("admin_claims"), {"status": "APPROVED"})
        self.assertEqual(list(response.context["claims"]), [self.pending_claim])

        rejected_claim = ClaimRequest.objects.create(
            item=self.found_report,
            claimant=self.other_member,
            message="I can identify the keyring.",
        )
        reject_url = reverse(
            "admin_claim_decision", args=[rejected_claim.pk, "reject"]
        )
        self.assertRedirects(
            self.client.post(reject_url),
            reverse("admin_claim_detail", args=[rejected_claim.pk]),
        )
        rejected_claim.refresh_from_db()
        self.assertEqual(rejected_claim.status, ClaimRequest.REJECTED)

    def test_user_search_role_filter_detail_and_protected_delete(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("admin_users"), {"q": "other", "role": "user"})
        self.assertEqual([user.username for user in response.context["users"]], ["other"])
        response = self.client.get(reverse("admin_users"), {"q": "Member Person"})
        self.assertEqual([user.username for user in response.context["users"]], ["member"])
        self.assertEqual(
            self.client.get(reverse("admin_users"), {"role": "admin"})
            .context["users"]
            .count(),
            1,
        )
        self.assertEqual(
            self.client.get(reverse("admin_user_detail", args=[self.member.pk])).status_code,
            200,
        )

        delete_url = reverse("admin_user_delete", args=[self.other_member.pk])
        self.assertEqual(self.client.get(delete_url).status_code, 200)
        self.assertRedirects(self.client.post(delete_url), reverse("admin_users"))
        self.assertFalse(User.objects.filter(pk=self.other_member.pk).exists())

        self.assertRedirects(
            self.client.post(reverse("admin_user_delete", args=[self.admin.pk])),
            reverse("admin_users"),
        )
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())

    def test_non_staff_cannot_access_admin_routes(self):
        self.client.force_login(self.member)
        for route in (
            reverse("admin_dashboard"),
            reverse("admin_reports"),
            reverse("admin_claims"),
            reverse("admin_users"),
        ):
            with self.subTest(route=route):
                self.assertEqual(self.client.get(route).status_code, 403)

    def test_admin_post_actions_require_csrf(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.admin)
        response = csrf_client.post(
            reverse("admin_report_status", args=[self.lost_report.pk]),
            {"status": ItemReport.RETURNED},
        )
        self.assertEqual(response.status_code, 403)
        self.lost_report.refresh_from_db()
        self.assertEqual(self.lost_report.status, ItemReport.OPEN)
