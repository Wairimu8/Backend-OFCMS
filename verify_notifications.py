#!/usr/bin/env python
"""
Verify that notifications are now role-specific
"""

import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'OFCMS.settings')
django.setup()

from notifications.models import Notification
from accounts.models import UserProfile
from django.contrib.auth.models import User

print("\n" + "="*80)
print("NOTIFICATION VERIFICATION - CHECKING ROLE-SPECIFIC DISTRIBUTION")
print("="*80 + "\n")

# Group users by role
dcs_officers = UserProfile.objects.filter(role='dcs_officer').values_list('user', flat=True)
orphanage_admins = UserProfile.objects.filter(role='orphanage_admin').values_list('user', flat=True)
social_workers = UserProfile.objects.filter(role='social_worker').values_list('user', flat=True)

def show_notifications(role_name, user_ids):
    print(f"\n{role_name}:")
    print("-" * 80)
    
    for user_id in user_ids:
        user = User.objects.get(id=user_id)
        notifications = Notification.objects.filter(recipient=user)
        print(f"\n  👤 {user.username}:")
        
        for notif in notifications:
            status = "✓ Unread" if not notif.read else "  Read   "
            print(f"     {status} | {notif.message}")
        
        if not notifications:
            print(f"     (No notifications)")

# Show DCS Officer notifications
show_notifications("🔵 DCS OFFICERS", dcs_officers)

# Show Orphanage Admin notifications
show_notifications("🟡 ORPHANAGE ADMINS", orphanage_admins)

# Show Social Worker notifications
show_notifications("🟢 SOCIAL WORKERS", social_workers)

# Final verification
print("\n" + "="*80)
print("VERIFICATION RESULTS")
print("="*80 + "\n")

# Check that social workers DON'T see "placement review" notification
placement_review_msg = "📋 A new placement request has been submitted and is awaiting your review."
sw_with_placement = Notification.objects.filter(
    recipient__in=social_workers,
    message=placement_review_msg
).count()

# Check that DCS officers DO see "placement review" notification
dcs_with_placement = Notification.objects.filter(
    recipient__in=dcs_officers,
    message=placement_review_msg
).count()

print(f"✓ Placement review notification sent to DCS Officers: {dcs_with_placement} (Expected: {len(list(dcs_officers))})")
print(f"✓ Placement review notification sent to Social Workers: {sw_with_placement} (Expected: 0)")

if sw_with_placement == 0 and dcs_with_placement > 0:
    print("\n✅ SUCCESS! Notifications are now correctly role-specific!")
else:
    print("\n⚠️  WARNING: Some notifications may still be incorrectly assigned.")

print("\n" + "="*80 + "\n")
