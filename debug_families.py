#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'OFCMS.settings')
django.setup()

from placements.models import FosterFamily, PlacementHistory
from placements.serializers import FosterFamilySerializer

print("=== Foster Families ===")
families = FosterFamily.objects.all()
print(f"Total families: {families.count()}")

for family in families[:5]:
    print(f"\nFamily: {family.family_name} (ID: {family.id})")
    
    # Check placements
    placements = family.placement_history.all()
    print(f"  Total placements: {placements.count()}")
    
    active = family.placement_history.filter(end_date__isnull=True)
    print(f"  Active placements (end_date is NULL): {active.count()}")
    
    for p in active:
        print(f"    - {p.child.first_name} {p.child.last_name} (placed: {p.placement_date})")

print("\n=== Testing Serializer ===")
for family in families[:2]:
    serializer = FosterFamilySerializer(family)
    data = serializer.data
    print(f"\nFamily: {data.get('family_name')}")
    print(f"Active placements: {data.get('active_placements')}")
    print(f"Placement count: {data.get('placement_count')}")
