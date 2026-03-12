from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from notifications.models import Notification


class Command(BaseCommand):
    help = 'Create sample notifications for all users'

    def handle(self, *args, **options):
        users = User.objects.all()
        if not users:
            self.stdout.write(self.style.WARNING('No users found in database.'))
            return

        messages = [
            'Welcome to the OFCMS system! Please take a moment to review your dashboard.',
            'A new placement request has been submitted and is awaiting your review.',
            'Reminder: there are follow-up visits scheduled for this week.',
            'Please update your profile information to keep your account current.',
        ]

        created = 0
        for user in users:
            for msg in messages:
                # Avoid duplicating identical notifications for the same user
                notif, was_created = Notification.objects.get_or_create(
                    recipient=user,
                    message=msg,
                    defaults={'read': False}
                )
                if was_created:
                    created += 1

        if created:
            self.stdout.write(self.style.SUCCESS(f'Created {created} sample notifications.'))
        else:
            self.stdout.write(self.style.WARNING('Sample notifications already exist.'))
