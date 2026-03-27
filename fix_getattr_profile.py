#!/usr/bin/env python
"""
Script to replace all getattr(.*\.profile, None) with get_user_profile()
in placements/views.py file.

This fixes the permission check failures caused by DRF not eager-loading
the OneToOneField profile relationship.
"""

import re
import sys

FILE_PATH = 'placements/views.py'

def fix_getattr_calls():
    """Replace getattr profile calls with get_user_profile() function"""
    
    with open(FILE_PATH, 'r') as f:
        content = f.read()
    
    original_count = len(re.findall(r'getattr\([^,]+\.profile', content))
    print(f"Found {original_count} instances of 'getattr(*.profile...)'")
    
    # Replace different patterns of getattr calls
    patterns = [
        # Pattern: getattr(self.request.user, 'profile', None)
        (r'getattr\(self\.request\.user,\s*[\'"]profile[\'"]\s*,\s*None\)',
         'get_user_profile(self.request.user)'),
        
        # Pattern: getattr(request.user, 'profile', None)
        (r'getattr\(request\.user,\s*[\'"]profile[\'"]\s*,\s*None\)',
         'get_user_profile(request.user)'),
        
        # Pattern: getattr(user, 'profile', None)
        (r'getattr\(user,\s*[\'"]profile[\'"]\s*,\s*None\)',
         'get_user_profile(user)'),
    ]
    
    new_content = content
    for pattern, replacement in patterns:
        new_content = re.sub(pattern, replacement, new_content)
    
    # Verify we made replacements
    new_count = len(re.findall(r'getattr\([^,]+\.profile', new_content))
    replaced = original_count - new_count
    
    print(f"✓ Replaced {replaced} instances")
    print(f"✓ Remaining: {new_count} instances")
    
    # Write back the file
    with open(FILE_PATH, 'w') as f:
        f.write(new_content)
    
    print(f"✓ Updated {FILE_PATH}")
    print("\nRun 'python manage.py check' to verify all changes are correct")

if __name__ == '__main__':
    try:
        fix_getattr_calls()
    except FileNotFoundError:
        print(f"Error: {FILE_PATH} not found. Run this script from the project root directory.")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
