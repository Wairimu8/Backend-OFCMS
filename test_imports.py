import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'OFCMS.settings')
django.setup()

print('Testing backend imports...')
try:
    from followups.views import SocialWorkerAssignmentViewSet
    print('✓ SocialWorkerAssignmentViewSet imported')
    
    from followups.dcs_management_views import DCSOfficerManagementViewSet
    print('✓ DCSOfficerManagementViewSet imported')
    
    from followups.dcs_dashboard_views import DCSDashboardViewSet
    print('✓ DCSDashboardViewSet imported')
    
    from followups.social_worker_dashboard_views import SocialWorkerDashboardViewSet
    print('✓ SocialWorkerDashboardViewSet imported')
    
    from accounts.permissions import get_user_profile
    print('✓ get_user_profile imported')
    
    print('\n✓ All modules loaded successfully!')
    
except Exception as e:
    print(f'✗ Error: {e}')
    import traceback
    traceback.print_exc()
    sys.exit(1)
