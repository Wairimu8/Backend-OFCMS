import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'OFCMS.settings')
django.setup()

from django.contrib.auth import authenticate
from django.contrib.auth.models import User

# Test authentication
user = authenticate(username='admin', password='admin')
print(f"Authenticate with 'admin'/'admin': {user}")

# Check admin user
admin_user = User.objects.get(username='admin')
print(f"\nAdmin user info:")
print(f"  Username: {admin_user.username}")
print(f"  Password hash: {admin_user.password[:50]}...")
print(f"  Is active: {admin_user.is_active}")
print(f"  Is staff: {admin_user.is_staff}")

# Test with different passwords
print(f"\nTesting different passwords...")
user2 = authenticate(username='admin', password='password')
print(f"Authenticate with 'admin'/'password': {user2}")

user3 = authenticate(username='admin', password='12345678')
print(f"Authenticate with 'admin'/'12345678': {user3}")

# Reset password to 'admin'
print(f"\nResetting admin password to 'admin'...")
admin_user.set_password('admin')
admin_user.save()
print(f"Password reset successful!")

# Test again
user_test = authenticate(username='admin', password='admin')
print(f"Authenticate with 'admin'/'admin' after reset: {user_test}")
