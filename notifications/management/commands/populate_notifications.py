from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from notifications.models import Notification
from accounts.models import UserProfile


class Command(BaseCommand):
    help = 'Create sample notifications for users based on their role'

    def handle(self, *args, **options):
        users = User.objects.all()
        if not users:
            self.stdout.write(self.style.WARNING('No users found in database.'))
            return

        created = 0
        
        for user in users:
            try:
                profile = UserProfile.objects.get(user=user)
                role = profile.role
            except UserProfile.DoesNotExist:
                role = None
            
            # Create role-specific notifications
            messages = []
            
            if role == 'dcs_officer':
                messages = [
                    'Welcome to the OFCMS system! You have access to DCS Officer features.',
                    '📋 A new placement request has been submitted and is awaiting your review.',
                    '⚠️ Reminder: There are overdue follow-up visits that need attention.',
                ]
            elif role == 'orphanage_admin':
                messages = [
                    'Welcome to the OFCMS system! You have access to Orphanage Admin features.',
                    '✓ Your placement request has been reviewed by the DCS officer.',
                    '📝 Please update your orphanage information to keep records current.',
                ]
            elif role == 'social_worker':
                messages = [
                    'Welcome to the OFCMS system! You have access to Social Worker features.',
                    '👶 You have new cases assigned to you. Please review them in your dashboard.',
                    '📅 Reminder: Follow-up visits are scheduled for this week.',
                ]
            else:
                # Default messages for users without a role
                messages = [
                    'Welcome to the OFCMS system! Please set up your profile.',
                ]
            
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
            self.stdout.write(self.style.SUCCESS(f'Created {created} role-specific sample notifications.'))
        else:
            self.stdout.write(self.style.WARNING('Sample notifications already exist.'))
