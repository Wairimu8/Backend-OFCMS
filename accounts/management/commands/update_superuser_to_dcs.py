from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from accounts.models import UserProfile, Role


class Command(BaseCommand):
    help = 'Update superuser to DCS Officer role'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            type=str,
            help='Username of the superuser to update (default: admin)',
            default='admin'
        )

    def handle(self, *args, **options):
        username = options['username']

        try:
            # Get the superuser
            user = User.objects.get(username=username, is_superuser=True)
            self.stdout.write(f'Found superuser: {user.username}')

            # Get or create profile
            profile, created = UserProfile.objects.get_or_create(
                user=user,
                defaults={'role': Role.DCS_OFFICER}
            )

            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'Created new profile for {user.username} with DCS Officer role')
                )
            else:
                old_role = profile.role
                profile.role = Role.DCS_OFFICER
                profile.save()
                self.stdout.write(
                    self.style.SUCCESS(f'Updated {user.username} role from {old_role} to DCS Officer')
                )

            # Verify the update
            profile.refresh_from_db()
            self.stdout.write(
                self.style.SUCCESS(
                    f'✅ {user.username} is now a DCS Officer (System Custodian)\n'
                    f'   - Django Superuser: {user.is_superuser}\n'
                    f'   - Staff Status: {user.is_staff}\n'
                    f'   - Application Role: {profile.get_role_display()}'
                )
            )

        except User.DoesNotExist:
            self.stderr.write(
                self.style.ERROR(f'No superuser found with username: {username}')
            )
        except Exception as e:
            self.stderr.write(
                self.style.ERROR(f'Error updating superuser: {str(e)}')
            )