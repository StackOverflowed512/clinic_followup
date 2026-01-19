from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from datetime import date, timedelta
from core.models import Clinic, UserProfile, FollowUp, PublicViewLog


class ClinicModelTest(TestCase):
    """Test Clinic model functionality."""

    def test_clinic_code_unique(self):
        """Test that clinic codes are unique across multiple instances."""
        clinic1 = Clinic.objects.create(name="Clinic A")
        clinic2 = Clinic.objects.create(name="Clinic B")
        clinic3 = Clinic.objects.create(name="Clinic C")
        
        # All clinic codes should be generated
        self.assertTrue(clinic1.clinic_code)
        self.assertTrue(clinic2.clinic_code)
        self.assertTrue(clinic3.clinic_code)
        
        # All clinic codes should be unique
        codes = [clinic1.clinic_code, clinic2.clinic_code, clinic3.clinic_code]
        self.assertEqual(len(codes), len(set(codes)), "Clinic codes are not unique")


class FollowUpModelTest(TestCase):
    """Test FollowUp model functionality."""

    def setUp(self):
        """Set up test data."""
        self.clinic = Clinic.objects.create(name="Test Clinic")
        self.user = User.objects.create_user(username="testuser", password="testpass")
        UserProfile.objects.create(user=self.user, clinic=self.clinic)

    def test_public_token_unique(self):
        """Test that public tokens are unique across multiple follow-ups."""
        followup1 = FollowUp.objects.create(
            clinic=self.clinic,
            created_by=self.user,
            patient_name="Patient 1",
            phone="1234567890",
            language="en",
            due_date=date.today() + timedelta(days=1)
        )
        followup2 = FollowUp.objects.create(
            clinic=self.clinic,
            created_by=self.user,
            patient_name="Patient 2",
            phone="0987654321",
            language="hi",
            due_date=date.today() + timedelta(days=2)
        )
        followup3 = FollowUp.objects.create(
            clinic=self.clinic,
            created_by=self.user,
            patient_name="Patient 3",
            phone="5555555555",
            language="en",
            due_date=date.today() + timedelta(days=3)
        )
        
        # All tokens should be generated
        self.assertTrue(followup1.public_token)
        self.assertTrue(followup2.public_token)
        self.assertTrue(followup3.public_token)
        
        # All tokens should be unique
        tokens = [followup1.public_token, followup2.public_token, followup3.public_token]
        self.assertEqual(len(tokens), len(set(tokens)), "Public tokens are not unique")


class DashboardAuthenticationTest(TestCase):
    """Test dashboard authentication requirements."""

    def setUp(self):
        """Set up test client."""
        self.client = Client()

    def test_dashboard_requires_authentication(self):
        """Test that dashboard redirects unauthenticated users."""
        response = self.client.get(reverse('dashboard'))
        
        # Should redirect to login
        self.assertEqual(response.status_code, 302)
        self.assertIn('/admin/login/', response.url)


class ClinicIsolationTest(TestCase):
    """Test that users cannot access other clinics' data."""

    def setUp(self):
        """Set up two clinics with users and follow-ups."""
        # Clinic A
        self.clinic_a = Clinic.objects.create(name="Clinic A")
        self.user_a = User.objects.create_user(username="user_a", password="pass_a")
        UserProfile.objects.create(user=self.user_a, clinic=self.clinic_a)
        self.followup_a = FollowUp.objects.create(
            clinic=self.clinic_a,
            created_by=self.user_a,
            patient_name="Patient A",
            phone="1111111111",
            language="en",
            due_date=date.today() + timedelta(days=1)
        )
        
        # Clinic B
        self.clinic_b = Clinic.objects.create(name="Clinic B")
        self.user_b = User.objects.create_user(username="user_b", password="pass_b")
        UserProfile.objects.create(user=self.user_b, clinic=self.clinic_b)
        self.followup_b = FollowUp.objects.create(
            clinic=self.clinic_b,
            created_by=self.user_b,
            patient_name="Patient B",
            phone="2222222222",
            language="hi",
            due_date=date.today() + timedelta(days=2)
        )
        
        self.client = Client()

    def test_user_cannot_access_other_clinic_followups(self):
        """Test that User A cannot access Clinic B's follow-ups."""
        # Login as User A
        self.client.login(username="user_a", password="pass_a")
        
        # Try to access dashboard
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        
        # Should only see Clinic A's follow-up
        followups = response.context['followups']
        self.assertEqual(followups.count(), 1)
        self.assertEqual(followups.first().patient_name, "Patient A")
        
        # Try to edit Clinic B's follow-up (should fail)
        response = self.client.get(reverse('edit_followup', kwargs={'pk': self.followup_b.pk}))
        self.assertEqual(response.status_code, 404)  # Not found because queryset is filtered


class PublicViewLogTest(TestCase):
    """Test that public page visits create logs."""

    def setUp(self):
        """Set up test data."""
        self.clinic = Clinic.objects.create(name="Test Clinic")
        self.user = User.objects.create_user(username="testuser", password="testpass")
        UserProfile.objects.create(user=self.user, clinic=self.clinic)
        self.followup = FollowUp.objects.create(
            clinic=self.clinic,
            created_by=self.user,
            patient_name="Test Patient",
            phone="1234567890",
            language="en",
            due_date=date.today() + timedelta(days=1)
        )
        self.client = Client()

    def test_public_page_visit_creates_log(self):
        """Test that visiting public page creates a PublicViewLog entry."""
        # Get initial count
        initial_count = PublicViewLog.objects.filter(followup=self.followup).count()
        self.assertEqual(initial_count, 0)
        
        # Visit public page
        response = self.client.get(
            reverse('public_followup', kwargs={'public_token': self.followup.public_token})
        )
        self.assertEqual(response.status_code, 200)
        
        # Check that log was created
        final_count = PublicViewLog.objects.filter(followup=self.followup).count()
        self.assertEqual(final_count, 1)
        
        # Verify log details
        log = PublicViewLog.objects.filter(followup=self.followup).first()
        self.assertEqual(log.followup, self.followup)
        self.assertIsNotNone(log.viewed_at)
