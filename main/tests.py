from datetime import timedelta

from django.test import TestCase as DjangoTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from users.models import CustomUser, PremiumUser

from .models import Analysis, Book, Indicator, Lesson, Note

PASSWORD = 'pass-12345'


@override_settings(SECURE_SSL_REDIRECT=False)
class TestCase(DjangoTestCase):
    """The test client speaks plain HTTP, so skip the HTTPS redirect that is active when DEBUG is off."""


def make_user(username, plan=None, expired=False):
    user = CustomUser.objects.create_user(username, email=f'{username}@example.com', password=PASSWORD)
    if plan:
        now = timezone.now()
        end = now - timedelta(days=1) if expired else now + timedelta(days=30)
        PremiumUser.objects.create(user=user, premium_type=plan, subscription_start=now - timedelta(days=31),
                                   subscription_end=end)
    return user


def make_content():
    lessons, indicators, books = {}, {}, {}
    for kind in ('normal', 'standard', 'pro'):
        lessons[kind] = Lesson.objects.create(
            title=f'lesson {kind}', lesson_text='text', lesson_photo_1='a.png', lesson_photo_2='b.png',
            lesson_type=kind)
        indicators[kind] = Indicator.objects.create(
            title=f'indicator {kind}', indicator_text='text', indicator_photo='a.png', indicator_type=kind)
        books[kind] = Book.objects.create(name=f'book {kind}', pdf_file='a.pdf', book_type=kind)
    return lessons, indicators, books


class PremiumAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.lessons, cls.indicators, cls.books = make_content()
        cls.users = {
            'free': make_user('free'),
            'standard': make_user('standard', 'standard'),
            'pro': make_user('pro', 'pro'),
            'expired': make_user('expired', 'pro', expired=True),
        }

    def status(self, who, url_name, obj):
        self.client.logout()
        if who != 'anonymous':
            self.client.force_login(self.users[who])
        return self.client.get(reverse(url_name, args=[obj.pk])).status_code

    def check_matrix(self, url_name, objects, allowed):
        for who, kinds in allowed.items():
            for kind, obj in objects.items():
                with self.subTest(view=url_name, user=who, kind=kind):
                    expected = 200 if kind in kinds else 302
                    self.assertEqual(self.status(who, url_name, obj), expected)

    def test_lessons_and_indicators_need_a_matching_subscription(self):
        allowed = {
            'anonymous': [], 'free': [], 'expired': [],
            'standard': ['normal', 'standard'],
            'pro': ['normal', 'standard', 'pro'],
        }
        for name in ('lesson_detail', 'mobile_lesson_detail'):
            self.check_matrix(name, self.lessons, allowed)
        for name in ('indicator_detail', 'mobile_indicator_detail'):
            self.check_matrix(name, self.indicators, allowed)

    def test_books_follow_the_plan_but_normal_books_are_free(self):
        allowed = {
            'anonymous': ['normal'], 'free': ['normal'], 'expired': ['normal'],
            'standard': ['normal', 'standard'],
            'pro': ['normal', 'standard', 'pro'],
        }
        self.check_matrix('book_view', self.books, allowed)

    def test_denied_lesson_redirects_to_the_section_list(self):
        self.client.force_login(self.users['standard'])
        response = self.client.get(reverse('lesson_detail', args=[self.lessons['pro'].pk]))
        self.assertRedirects(response, reverse('lessons'))
        response = self.client.get(reverse('mobile_lesson_detail', args=[self.lessons['pro'].pk]))
        self.assertRedirects(response, reverse('mobile_lessons'))

    def test_lists_only_contain_allowed_types(self):
        expected = {'free': {'normal'}, 'standard': {'normal', 'standard'}, 'pro': {'normal', 'standard', 'pro'}}
        for who, kinds in expected.items():
            self.client.force_login(self.users[who])
            with self.subTest(user=who):
                lessons = self.client.get(reverse('lessons')).context['lessons'].paginator.object_list
                self.assertEqual({lesson.lesson_type for lesson in lessons}, kinds)
                indicators = self.client.get(reverse('indicators')).context['indicators'].paginator.object_list
                self.assertEqual({indicator.indicator_type for indicator in indicators}, kinds)
                books = self.client.get(reverse('books')).context['books']
                self.assertEqual({book.book_type for book in books}, kinds)

    def test_is_premium_flag_ignores_expired_subscriptions(self):
        for who, flag in {'free': False, 'standard': True, 'pro': True, 'expired': False}.items():
            self.client.force_login(self.users[who])
            with self.subTest(user=who):
                self.assertEqual(self.client.get(reverse('lessons')).context['is_premium'], flag)

    def test_analyses_are_split_into_open_and_locked(self):
        for kind in ('normal', 'standard', 'pro'):
            Analysis.objects.create(title=kind, analysis_text='x', analysis_photo='a.png', analysis_type=kind)

        def split(who):
            self.client.logout()
            if who != 'anonymous':
                self.client.force_login(self.users[who])
            combined = self.client.get(reverse('analyses')).context['combined_analyses']
            opened, locked = set(), set()
            for day in combined.values():
                opened |= {a.analysis_type for a in day['accessible']}
                locked |= {a.analysis_type for a in day['inaccessible']}
            return opened, locked

        self.assertEqual(split('anonymous'), (set(), set()))
        self.assertEqual(split('free'), ({'normal'}, {'standard', 'pro'}))
        self.assertEqual(split('standard'), ({'normal', 'standard'}, {'pro'}))
        self.assertEqual(split('pro'), ({'normal', 'standard', 'pro'}, set()))


class MissingObjectTests(TestCase):
    def test_missing_objects_return_404(self):
        user = make_user('pro', 'pro')
        self.client.force_login(user)
        for name in ('lesson_detail', 'mobile_lesson_detail', 'indicator_detail', 'mobile_indicator_detail',
                     'book_view', 'information_detail', 'mobile_information_detail', 'note_details',
                     'mobile_note_details'):
            with self.subTest(view=name):
                self.assertEqual(self.client.get(reverse(name, args=[99999])).status_code, 404)

    def test_missing_objects_return_404_for_anonymous_users_too(self):
        self.assertEqual(self.client.get(reverse('lesson_detail', args=[99999])).status_code, 404)


class NoteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = make_user('alice')
        cls.bob = make_user('bob')
        cls.alice_note = Note.objects.create(user=cls.alice, title='alice note', content='a')
        cls.bob_note = Note.objects.create(user=cls.bob, title='bob note', content='b')

    def test_anonymous_users_are_sent_to_login(self):
        for name in ('note_list', 'note_create', 'mobile_note_list', 'mobile_note_create'):
            with self.subTest(view=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 302)
                self.assertIn('login', response.url)

    def test_list_only_shows_own_notes(self):
        self.client.force_login(self.alice)
        notes = self.client.get(reverse('note_list')).context['notes']
        self.assertEqual(list(notes), [self.alice_note])

    def test_create_note(self):
        self.client.force_login(self.alice)
        response = self.client.post(reverse('note_create'), {'title': 'new', 'content': 'body'})
        self.assertRedirects(response, reverse('note_list'))
        self.assertTrue(Note.objects.filter(user=self.alice, title='new').exists())

    def test_read_edit_and_delete_own_note(self):
        self.client.force_login(self.alice)
        pk = self.alice_note.pk
        self.assertEqual(self.client.get(reverse('note_details', args=[pk])).status_code, 200)
        response = self.client.post(reverse('note_edit', args=[pk]), {'title': 'changed', 'content': 'c'})
        self.assertRedirects(response, reverse('note_details', args=[pk]))
        self.alice_note.refresh_from_db()
        self.assertEqual(self.alice_note.title, 'changed')
        response = self.client.post(reverse('note_delete', args=[pk]))
        self.assertRedirects(response, reverse('note_list'))
        self.assertFalse(Note.objects.filter(pk=pk).exists())

    def test_other_users_notes_are_not_reachable(self):
        self.client.force_login(self.alice)
        pk = self.bob_note.pk
        self.assertEqual(self.client.get(reverse('note_details', args=[pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('note_edit', args=[pk]), {'title': 'x', 'content': 'x'}).status_code,
                         404)
        self.assertEqual(self.client.post(reverse('note_delete', args=[pk])).status_code, 404)
        self.bob_note.refresh_from_db()
        self.assertEqual(self.bob_note.title, 'bob note')
