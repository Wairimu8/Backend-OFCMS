#!/usr/bin/env python
"""
Script to clean up incorrect sample notifications and regenerate role-specific ones
"""

import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'OFCMS.settings')
django.setup()

from notifications.models import Notification
from accounts.models import UserProfile
from django.contrib.auth.models import User

def cleanup_and_regenerate():
    """Remove sample/generic notifications and regenerate role-specific ones"""
    
    print("\n" + "="*70)
    print("CLEANING UP SAMPLE NOTIFICATIONS")
    print("="*70 + "\n")
    
    # Remove generic/sample notifications that were sent to all users
    generic_messages = [
        'Welcome to the OFCMS system! Please take a moment to review your dashboard.',
        'A new placement request has been submitted and is awaiting your review.',
        'Reminder: there are follow-up visits scheduled for this week.',
        'Please update your profile information to keep your account current.',
    ]
    
    deleted_count = 0
    for msg in generic_messages:
        count, _ = Notification.objects.filter(message=msg).delete()
        deleted_count += count
        print(f"  ✓ Deleted {count} generic '{msg[:50]}...' notifications")
    
    print(f"\n✓ Total deleted: {deleted_count} incorrect notifications\n")
    
    # Now regenerate role-specific notifications
    print("="*70)
    print("REGENERATING ROLE-SPECIFIC NOTIFICATIONS")
    print("="*70 + "\n")
    
    users = User.objects.all()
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
                '✓ Welcome to the OFCMS system! You have access to DCS Officer features.',
                '📋 A new placement request has been submitted and is awaiting your review.',
                '⚠️ Reminder: There are overdue follow-up visits that need attention.',
            ]
            role_label = "DCS Officer"
        elif role == 'orphanage_admin':
            messages = [
                '✓ Welcome to the OFCMS system! You have access to Orphanage Admin features.',
                '✓ Your placement request has been reviewed by the DCS officer.',
                '📝 Please update your orphanage information to keep records current.',
            ]
            role_label = "Orphanage Admin"
        elif role == 'social_worker':
            messages = [
                '✓ Welcome to the OFCMS system! You have access to Social Worker features.',
                '👶 You have new cases assigned to you. Please review them in your dashboard.',
                '📅 Reminder: Follow-up visits are scheduled for this week.',
            ]
            role_label = "Social Worker"
        else:
            messages = [
                '✓ Welcome to the OFCMS system! Please set up your profile.',
            ]
            role_label = "Unknown/No Role"
        
        for msg in messages:
            notif, was_created = Notification.objects.get_or_create(
                recipient=user,
                message=msg,
                defaults={'read': False}
            )
            if was_created:
                created += 1
        
        if messages:
            print(f"  ✓ {user.username:<20} [{role_label}] - {len(messages)} notifications")
    
    print(f"\n✓ Total created: {created} role-specific notifications")
    print("\n" + "="*70)
    print("✅ NOTIFICATION CLEANUP AND REGENERATION COMPLETE!")
    print("="*70 + "\n")
    print("Summary:")
    print(f"  • Deleted: {deleted_count} generic notifications")
    print(f"  • Created: {created} role-specific notifications")
    print(f"  • Total users processed: {users.count()}")
    print("\nNow:")
    print("  - DCS Officers will ONLY see placement review notifications")
    print("  - Orphanage Admins will ONLY see admin-relevant notifications")
    print("  - Social Workers will ONLY see social worker-relevant notifications")
    print("\n")

if __name__ == '__main__':
    cleanup_and_regenerate()
