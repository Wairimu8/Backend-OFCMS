#!/usr/bin/env python
"""Fix orphanage assignments for Cynthia and children"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'OFCMS.settings')
django.setup()

from accounts.models import UserProfile, Orphanage
from ChildPlacement.models import Child

# Get the single orphanage
orphanage = Orphanage.objects.first()

# Assign Cynthia's profile to Baraka Children's Home
cynthia_profile = UserProfile.objects.get(user__username='Cynthia')
cynthia_profile.orphanage = orphanage
cynthia_profile.save()
print(f"✓ Assigned Cynthia to {orphanage.name}")

# Assign all orphans without an orphanage to Baraka Children's Home
orphans = Child.objects.filter(orphanage__isnull=True)
count = orphans.count()
orphans.update(orphanage=orphanage)
print(f"✓ Assigned {count} children to {orphanage.name}")

# Verify
print(f"\nVerification:")
print(f"Children in {orphanage.name}: {Child.objects.filter(orphanage=orphanage).count()}")
print(f"Cynthia's orphanage: {cynthia_profile.orphanage.name}")
