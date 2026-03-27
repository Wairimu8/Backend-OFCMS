#!/usr/bin/env python
"""
Fix script to create missing PlacementHistory records for already-approved placements.
Run this once to migrat e existing data.

Usage: python manage.py shell < fix_existing_placements.py
"""

import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'OFCMS.settings')
django.setup()

from placements.models import PlacementRequest, PlacementHistory
from django.utils import timezone

def fix_existing_placements():
    """
    For all approved placement requests that don't have a corresponding PlacementHistory,
    create one now.
    """
    approved_requests = PlacementRequest.objects.filter(status='Approved')
    fixed_count = 0
    skipped_count = 0
    
    print(f"Found {approved_requests.count()} approved placement requests")
    
    for placement in approved_requests:
        # Check if PlacementHistory already exists
        existing = PlacementHistory.objects.filter(
            child=placement.child,
            family=placement.family,
            end_date__isnull=True
        ).exists()
        
        if existing:
            print(f"✓ SKIPPED: {placement.child.first_name} {placement.child.last_name} -> {placement.family.family_name} (already has placement history)")
            skipped_count += 1
        else:
            # Create PlacementHistory
            placement_history = PlacementHistory.objects.create(
                child=placement.child,
                family=placement.family,
                placed_by=placement.reviewed_by,  # Use the DCS officer who approved
                placement_date=placement.reviewed_date.date() if placement.reviewed_date else timezone.now().date(),
                notes=f"Migrated from approved placement request {placement.id}"
            )
            print(f"✓ CREATED: {placement.child.first_name} {placement.child.last_name} -> {placement.family.family_name}")
            fixed_count += 1
    
    print(f"\n{'='*60}")
    print(f"Migration complete!")
    print(f"  Created: {fixed_count} new PlacementHistory records")
    print(f"  Skipped: {skipped_count} (already had history)")
    print(f"  Total:   {approved_requests.count()} approved placements")
    print(f"{'='*60}")

if __name__ == '__main__':
    fix_existing_placements()
