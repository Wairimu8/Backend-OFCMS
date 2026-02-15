from django.core.management.base import BaseCommand
from django.utils import timezone
from django.contrib.auth.models import User
from followups.models import FollowUpVisit
from notifications.models import Notification
from accounts.models import UserProfile, Role


class Command(BaseCommand):
    help = 'Send notifications for overdue follow-up visits'

    def handle(self, *args, **options):
        today = timezone.now().date()
        
        # Find overdue visits (scheduled date has passed and status is still Scheduled)
        overdue_visits = FollowUpVisit.objects.filter(
            scheduled_date__lt=today,
            status='Scheduled'
        ).select_related('child', 'scheduled_by')
        
        notification_count = 0
        
        for visit in overdue_visits:
            # Get social workers and admins to notify
            social_workers = User.objects.filter(
                profile__role=Role.SOCIAL_WORKER
            )
            admins = User.objects.filter(is_staff=True)
            
            recipients = social_workers.union(admins).distinct()
            
            message = (
                f"Follow-up visit for {visit.child.first_name} {visit.child.last_name} "
                f"(Reg: {visit.child.registration_number}) scheduled for {visit.scheduled_date} "
                f"is overdue and has not been completed."
            )
            
            for recipient in recipients:
                notification, created = Notification.objects.get_or_create(
                    recipient=recipient,
                    message=message,
                    defaults={'read': False}
                )
                if created:
                    notification_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(
                            f"Created notification for {recipient.username}: "
                            f"Overdue visit for {visit.child.first_name} {visit.child.last_name}"
                        )
                    )
        
        if notification_count == 0:
            self.stdout.write(self.style.WARNING("No overdue visits found"))
        else:
            self.stdout.write(
                self.style.SUCCESS(f"Successfully created {notification_count} notifications")
            )
