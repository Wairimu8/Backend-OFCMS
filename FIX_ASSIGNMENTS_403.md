# Fix for 403 Forbidden Errors on Assignments Endpoint

## Problem Identified
The `/api/followups/assignments/` endpoint was returning **HTTP 403 Forbidden** even though authenticated users were sending valid tokens. The issue was that:

1. **Some users didn't have UserProfile records** - When the permission check tried `user.profile`, it raised `UserProfile.DoesNotExist`
2. **Silent failures in permission checks** - The old code used `getattr(user, 'profile', None)` which would silently return None, causing permission checks to fail

## Solution Implemented

### 1. Created Utility Functions in `accounts/permissions.py`
- `get_user_profile(user)` - Safely retrieves or creates user profile automatically
- `user_has_role(user, allowed_roles)` - Checks if user has required role(s)
- These functions handle missing profiles gracefully and log warnings

### 2. Updated All ViewSets in `followups/views.py`
- `SocialWorkerAssignmentViewSet` 
- `CaseNoteViewSet`
- `FollowUpVisitViewSet`
- `WelfareAssessmentViewSet`

All now use the new utility functions with better error logging.

## Testing Results
✅ GET `/api/followups/assignments/` - Status 200
✅ POST `/api/followups/assignments/` - Status 201  (Successfully created assignment)

## Required Next Step: RESTART DJANGO SERVER

The backend code has been updated, but the running Django development server still has the old code in memory. You must restart it:

### On Windows (PowerShell):
```powershell
# Stop the current server (Ctrl+C in terminal where it's running)

# Restart:
cd "C:\Users\Cynthia Maina\OneDrive\Desktop\Backend-orphan"
.\.venv\Scripts\python.exe manage.py runserver
```

## After Restart
Once the server restarts, test in your browser:
1. Go to the Placements page or Social Worker Management
2. Try to create an assignment
3. You should see it complete successfully (no more 403 errors)

## What the Fix Does

### Before
```
User without profile attempts assignment
→ getattr(user, 'profile', None) returns None
→ Permission check fails silently
→ 403 Forbidden returned
```

### After
```
User without profile attempts assignment
→ get_user_profile(user) creates profile if missing
→ Logs warning: "User X missing profile - creating default"
→ Permission check passes (or fails with clear reason)
→ Assignment created successfully (201) or clear error message
```

## Key Changes
1. **Automatic profile creation** - Users without profiles get one automatically with default role
2. **Better logging** - All permission failures are logged with user info
3. **Consistent permission checks** - All views now use the same utility functions
4. **Graceful degradation** - Handles edge cases without silent failures

## Files Modified
- `accounts/permissions.py` - Added utility functions
- `followups/views.py` - Updated all ViewSets to use utilities

## Verification
Run this in Django shell to verify setup:
```python
from accounts.permissions import get_user_profile
from django.contrib.auth.models import User

user = User.objects.get(username='Cynthia')
profile = get_user_profile(user)
print(f"Role: {profile.role}")  # Should print: dcs_officer
```
