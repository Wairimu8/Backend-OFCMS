#!/usr/bin/env python
"""
Comprehensive test to verify the complete placement fix
"""

import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'OFCMS.settings')
django.setup()

from placements.models import FosterFamily, PlacementHistory, PlacementRequest
from ChildPlacement.models import Child

print("\n" + "="*70)
print("COMPREHENSIVE PLACEMENT FIX VERIFICATION TEST")
print("="*70 + "\n")

# Test 1: Check PlacementHistory Records
print("TEST 1: Verify PlacementHistory Records")
print("-" * 70)
placements = PlacementHistory.objects.filter(end_date__isnull=True)
print(f"Total active placements in PlacementHistory: {placements.count()}\n")

for placement in placements:
    print(f"  • {placement.child.first_name} {placement.child.last_name}")
    print(f"    → Family: {placement.family.family_name}")
    print(f"    → Placement Date: {placement.placement_date}")
    print(f"    → Status: {'ACTIVE ✓' if placement.end_date is None else 'ENDED'}")
    print()

# Test 2: Check that families show correct active placements
print("\nTEST 2: Verify Family -> Children Relationship")
print("-" * 70)
families_with_placements = FosterFamily.objects.filter(
    placement_history__end_date__isnull=True
).distinct()

print(f"Families with active placements: {families_with_placements.count()}\n")

for family in families_with_placements:
    active = family.placement_history.filter(end_date__isnull=True)
    print(f"Family: {family.family_name}")
    print(f"  Active children: {active.count()}")
    for placement in active:
        print(f"    - {placement.child.first_name} {placement.child.last_name} (ID: {placement.child.id})")
    print()

# Test 3: Check PlacementRequest status
print("TEST 3: Verify Placement Request Status")
print("-" * 70)
approved_requests = PlacementRequest.objects.filter(status='Approved')
print(f"Approved placement requests: {approved_requests.count()}\n")

for request in approved_requests:
    has_history = PlacementHistory.objects.filter(
        child=request.child,
        family=request.family,
        end_date__isnull=True
    ).exists()
    
    status_icon = "✓" if has_history else "✗"
    print(f"  {status_icon} {request.child.first_name} {request.child.last_name}")
    print(f"    → {request.family.family_name}")
    print(f"    → Has PlacementHistory: {'YES' if has_history else 'NO'}")
    print()

# Test 4: Simulate API Response
print("TEST 4: Simulate API Response (Frontend would receive)")
print("-" * 70)
from placements.serializers import FosterFamilySerializer

smith_family = FosterFamily.objects.filter(family_name__icontains='Smith').first()
if smith_family:
    serializer = FosterFamilySerializer(smith_family)
    data = serializer.data
    
    print(f"GET /api/placements/families/{smith_family.id}/")
    print(f"Response: {{\n  ...")
    print(f"  'family_name': '{data['family_name']}',")
    print(f"  'placement_count': {data['placement_count']},")
    print(f"  'active_placements': [")
    
    for placement in data.get('active_placements', []):
        print(f"    {{")
        print(f"      'id': {placement['id']},")
        print(f"      'child': {placement['child']},")
        print(f"      'child_name': '{placement['child_name']}',")
        print(f"      'child_details': {{")
        print(f"        'first_name': '{placement['child_details']['first_name']}',")
        print(f"        'last_name': '{placement['child_details']['last_name']}'")
        print(f"      }},")
        print(f"      'placement_date': '{placement['placement_date']}'")
        print(f"    }},")
    
    print(f"  ]")
    print(f"  ...")
    print(f"}}")
    print()
    
    if data['active_placements']:
        print(f"✓ Smith Family now correctly shows assigned children!")
    else:
        print(f"✗ Problem: Smith Family has no active placements!")

print("\n" + "="*70)
print("TEST COMPLETE")
print("="*70 + "\n")
