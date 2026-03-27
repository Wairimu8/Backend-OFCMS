#!/usr/bin/env python
"""
Test script to verify that family details now include assigned children
"""

import os
import sys
import django
import json

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'OFCMS.settings')
django.setup()

from placements.models import FosterFamily
from placements.serializers import FosterFamilySerializer

# Find the Smith Family
smith_family = FosterFamily.objects.filter(family_name__icontains='Smith').first()

if smith_family:
    print(f"\n{'='*60}")
    print(f"Testing FosterFamilySerializer for: {smith_family.family_name}")
    print(f"{'='*60}\n")
    
    serializer = FosterFamilySerializer(smith_family)
    data = serializer.data
    
    print(f"Family Name: {data.get('family_name')}")
    print(f"Placement Count: {data.get('placement_count')}")
    print(f"\nActive Placements:")
    
    active_placements = data.get('active_placements', [])
    if active_placements:
        for placement in active_placements:
            print(f"\n  • Placement ID: {placement.get('id')}")
            print(f"    Child ID: {placement.get('child')}")
            print(f"    Child Name: {placement.get('child_name')}")
            child_details = placement.get('child_details', {})
            print(f"    Child Details:")
            print(f"      - First Name: {child_details.get('first_name')}")
            print(f"      - Last Name: {child_details.get('last_name')}")
            print(f"      - Reg Number: {child_details.get('registration_number')}")
            print(f"      - Status: {child_details.get('status')}")
            print(f"    Placement Date: {placement.get('placement_date')}")
    else:
        print("    ❌ No active placements found!")
    
    print(f"\n{'='*60}\n")
    
    # Also print full JSON for reference
    print("Full Serialized Data (JSON):")
    print(json.dumps(data, indent=2, default=str))
    
else:
    print("❌ Smith Family not found in database!")
