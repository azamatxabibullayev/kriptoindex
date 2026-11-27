from datetime import timedelta
from io import StringIO

from django.core import mail
from django.core.management import call_command
from django.test import Client, TestCase as DjangoTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import CustomUser, PremiumUser

PASSWORD = 'pass-12345'


@override_settings(SECURE_SSL_REDIRECT=False)
class TestCase(DjangoTestCase):
    """The test client speaks plain HTTP, so skip the HTTPS redirect that is active when DEBUG is off."""


def registration_data(**overrides):
    data = {
        'username': 'newuser',
        'email': 'newuser@example.com',
        'name': 'New',
        'surname': 'User',
        'password1': PASSWORD,
        'password2': PASSWORD,
    }
    data.update(overrides)
    return data


class RegistrationTests(TestCase):
    def test_register_accept_warning_and_land_on_profile(self):
        response = self.client.post(reverse('register'), registration_data())
        self.assertRedirects(response, reverse('warning'))
        user = CustomUser.objects.get(username='newuser')
        self.assertTrue(user.check_password(PASSWORD))
        self.assertEqual(len(user.id), 12)

        response = self.client.post(reverse('warning'), {'accept': ''})
        self.assertRedirects(response, reverse('profile'))
        self.assertEqual(self.client.get(reverse('profile')).status_code, 200)

    def test_declining_the_warning_sends_the_user_back_to_register(self):
        self.client.post(reverse('register'), registration_data())
        response = self.client.post(reverse('warning'), {'decline': ''})
        self.assertRedirects(response, reverse('register'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_mobile_registration_flow(self):
        response = self.client.post(reverse('mobile_register'), registration_data())
        self.assertRedirects(response, reverse('mobile_warning'))
        response = self.client.post(reverse('mobile_warning'), {'accept': ''})
        self.assertRedirects(response, reverse('mobile_profile'))

    def test_invalid_registrations_are_rejected(self):
        CustomUser.objects.create_user('taken', email='taken@example.com', password=PASSWORD)
        cases = {
            'duplicate username': registration_data(username='taken'),
            'duplicate email': registration_data(email='taken@example.com'),
            'password mismatch': registration_data(password2='different-123'),
            'short password': registration_data(password1='short', password2='short'),
        }
        for label, data in cases.items():
            with self.subTest(case=label):
                response = self.client.post(reverse('register'), data)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context['form'].errors)
        self.assertEqual(CustomUser.objects.count(), 1)


class LoginLogoutTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = CustomUser.objects.create_user('alice', email='alice@example.com', password=PASSWORD)

    def test_login_with_valid_credentials(self):
        response = self.client.post(reverse('login'), {'username': 'alice', 'password': PASSWORD})
        self.assertRedirects(response, reverse('profile'))
        self.assertEqual(self.client.session['_auth_user_id'], self.user.pk)

    def test_mobile_login_with_valid_credentials(self):
        response = self.client.post(reverse('mobile_login'), {'username': 'alice', 'password': PASSWORD})
        self.assertRedirects(response, reverse('mobile_profile'))

    def test_login_with_wrong_password_fails(self):
        response = self.client.post(reverse('login'), {'username': 'alice', 'password': 'wrong'})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_profile_requires_login(self):
        response = self.client.get(reverse('profile'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_logout_works_only_with_post(self):
        for name, target in (('logout', 'login'), ('mobile_logout', 'mobile_login')):
            with self.subTest(view=name):
                self.client.force_login(self.user)
                self.assertEqual(self.client.get(reverse(name)).status_code, 405)
                self.assertIn('_auth_user_id', self.client.session)
                response = self.client.post(reverse(name))
                self.assertRedirects(response, reverse(target))
                self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout_rejects_requests_without_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(reverse('logout')).status_code, 403)
        self.assertIn('_auth_user_id', client.session)

    def test_profile_pages_render_a_logout_form(self):
        self.client.force_login(self.user)
        for profile, logout in (('profile', 'logout'), ('mobile_profile', 'mobile_logout')):
            with self.subTest(view=profile):
                html = self.client.get(reverse(profile)).content.decode()
                self.assertIn(f'<form method="post" action="{reverse(logout)}"', html)
                self.assertIn('csrfmiddlewaretoken', html)


class CheckSubscriptionsCommandTests(TestCase):
    def make_subscriber(self, username, plan, days_left):
        now = timezone.now()
        user = CustomUser.objects.create_user(
            username, email=f'{username}@example.com', password=PASSWORD, user_type='premium')
        PremiumUser.objects.create(
            user=user, premium_type=plan, subscription_start=now - timedelta(days=40),
            subscription_end=now + timedelta(days=days_left))
        return user

    def test_expired_subscriptions_are_removed_and_users_return_to_normal(self):
        expired = self.make_subscriber('expired', 'pro', days_left=-1)
        active = self.make_subscriber('active', 'standard', days_left=10)

        call_command('check_subscriptions', stdout=StringIO())

        self.assertFalse(PremiumUser.objects.filter(user=expired).exists())
        self.assertTrue(PremiumUser.objects.filter(user=active).exists())
        expired.refresh_from_db()
        active.refresh_from_db()
        self.assertEqual(expired.user_type, 'normal')
        self.assertEqual(active.user_type, 'premium')


class PasswordResetEmailTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = CustomUser.objects.create_user('alice', email='alice@example.com', password=PASSWORD)

    def test_reset_link_uses_the_host_and_scheme_of_the_request(self):
        for name, secure, scheme in (('password_reset', False, 'http'), ('mobile_password_reset', True, 'https')):
            with self.subTest(view=name):
                mail.outbox.clear()
                self.client.post(reverse(name), {'email': 'alice@example.com'}, secure=secure)
                self.assertEqual(len(mail.outbox), 1)
                body = mail.outbox[0].body
                self.assertIn(f'{scheme}://testserver/', body)
                self.assertNotIn('kriptoindex.uz', body)

    def test_unknown_email_sends_nothing_but_looks_the_same(self):
        response = self.client.post(reverse('password_reset'), {'email': 'nobody@example.com'})
        self.assertRedirects(response, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 0)
