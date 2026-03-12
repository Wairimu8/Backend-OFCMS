from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from ChildPlacement.models import Child
from placements.models import FosterFamily
from accounts.models import UserProfile
from datetime import date

class Command(BaseCommand):
    help = 'Populate the database with sample data for testing'

    def handle(self, *args, **options):
        # Create sample users if they don't exist
        if not User.objects.filter(username='admin').exists():
            admin_user = User.objects.create_superuser(
                username='admin',
                email='admin@example.com',
                password='admin123',
                first_name='Admin',
                last_name='User'
            )
            UserProfile.objects.create(user=admin_user, role='orphanage_admin')

        if not User.objects.filter(username='social_worker').exists():
            sw_user = User.objects.create_user(
                username='social_worker',
                email='sw@example.com',
                password='sw123',
                first_name='Social',
                last_name='Worker'
            )
            UserProfile.objects.create(user=sw_user, role='social_worker')

        if not User.objects.filter(username='dcs_officer').exists():
            dcs_user = User.objects.create_user(
                username='dcs_officer',
                email='dcs@example.com',
                password='dcs123',
                first_name='DCS',
                last_name='Officer'
            )
            UserProfile.objects.create(user=dcs_user, role='dcs_officer')

        # Create sample children
        sample_children = [
            {
                'first_name': 'John',
                'last_name': 'Doe',
                'date_of_birth': date(2015, 5, 15),
                'gender': 'M',
                'registration_number': 'CH001',
                'status': 'Active',
            },
            {
                'first_name': 'Jane',
                'last_name': 'Smith',
                'date_of_birth': date(2014, 8, 22),
                'gender': 'F',
                'registration_number': 'CH002',
                'status': 'Active',
            },
            {
                'first_name': 'Michael',
                'last_name': 'Johnson',
                'date_of_birth': date(2016, 3, 10),
                'gender': 'M',
                'registration_number': 'CH003',
                'status': 'Placed',
            },
            {
                'first_name': 'Emily',
                'last_name': 'Brown',
                'date_of_birth': date(2013, 12, 5),
                'gender': 'F',
                'registration_number': 'CH004',
                'status': 'Active',
            },
            {
                'first_name': 'David',
                'last_name': 'Wilson',
                'date_of_birth': date(2017, 1, 30),
                'gender': 'M',
                'registration_number': 'CH005',
                'status': 'Inactive',
            },
        ]

        for child_data in sample_children:
            if not Child.objects.filter(registration_number=child_data['registration_number']).exists():
                Child.objects.create(**child_data)

        # Create sample families
        sample_families = [
            {
                'family_name': 'Smith Family',
                'address': '123 Main St, Cityville',
                'phone': '+1234567890',
                'email': 'smith@example.com',
                'primary_contact': 'Mr. Smith',
                'approved': True,
            },
            {
                'family_name': 'Johnson Household',
                'address': '456 Oak Ave, Townsville',
                'phone': '+1234567891',
                'email': 'johnson@example.com',
                'primary_contact': 'Mrs. Johnson',
                'approved': True,
            },
            {
                'family_name': 'Brown Residence',
                'address': '789 Pine Rd, Villagetown',
                'phone': '+1234567892',
                'email': 'brown@example.com',
                'primary_contact': 'Mr. Brown',
                'approved': False,
            },
            {
                'family_name': 'Davis Home',
                'address': '321 Elm St, Hamlet',
                'phone': '+1234567893',
                'email': 'davis@example.com',
                'primary_contact': 'Ms. Davis',
                'approved': True,
            },
        ]

        for family_data in sample_families:
            if not FosterFamily.objects.filter(family_name=family_data['family_name']).exists():
                FosterFamily.objects.create(**family_data)

        self.stdout.write(
            self.style.SUCCESS('Successfully populated sample data')
        )