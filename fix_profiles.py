import re
import os

os.chdir('c:\\Users\\Cynthia Maina\\OneDrive\\Desktop\\Backend-orphan')

files_to_fix = [
    'followups/dcs_dashboard_views.py',
    'followups/social_worker_dashboard_views.py',
    'followups/dcs_management_views.py',
]

pattern1 = r"getattr\(request\.user, ['\"]profile['\"], None\)"
pattern2 = r"getattr\(self\.request\.user, ['\"]profile['\"], None\)"

for file_path in files_to_fix:
    with open(file_path, 'r') as f:
        content = f.read()
    
    original = content
    content = re.sub(pattern1, 'get_user_profile(request.user)', content)
    content = re.sub(pattern2, 'get_user_profile(self.request.user)', content)
    
    if content != original:
        with open(file_path, 'w') as f:
            f.write(content)
        print(f'✓ Fixed {file_path}')
    else:
        print(f'✗ No changes in {file_path}')

print('\n✓ All followups files fixed!')
