from django.core.management.base import BaseCommand
from django.utils import timezone
from users.models import PremiumUser


class Command(BaseCommand):
    help = 'Removes expired subscriptions and returns their users to the free tier'

    def handle(self, *args, **kwargs):
        expired_subscriptions = PremiumUser.objects.filter(
            subscription_end__lte=timezone.now()
        ).select_related('user')

        count = 0
        for premium_user in expired_subscriptions:
            user = premium_user.user
            if user.user_type != 'normal':
                user.user_type = 'normal'
                user.save(update_fields=['user_type'])
            premium_user.delete()
            count += 1

        self.stdout.write(self.style.SUCCESS(f'Expired {count} subscription(s).'))
