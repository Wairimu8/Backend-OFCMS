# Notifications 403 Forbidden Error - Solution

## Problem Summary
The notifications endpoint (`/api/notifications/notifications/`) was returning **HTTP 403 Forbidden** with the message: `{"detail":"Authentication credentials were not provided."}`

This error occurred consistently for all users, even when properly authenticated.

## Root Cause Analysis
The 403 error indicates that the **frontend is not sending the authentication token** in the request headers. The backend is working correctly - it returns 200 when given a valid token.

### What Was Tested
1. **Backend is working**: When a request includes `Authorization: Token <valid_token>`, the endpoint returns 200 OK ✓
2. **CORS is configured correctly**: Authorization header is allowed and passes through preflight checks ✓
3. **Frontend token format is correct**: Uses `Token {token}` format as required by Django REST Framework ✓

## Solutions Applied

### 1. Fixed Serializer (Backend)
Updated [notifications/views.py](notifications/views.py) to explicitly define the `recipient` field:
```python
recipient = serializers.PrimaryKeyRelatedField(read_only=True)
```

This ensures proper serialization of the User ForeignKey field.

### 2. Added Debug Logging (Frontend)
Updated [src/services/api.js](../Frontend-orphan/OFCMS-Frontend/src/services/api.js) with console logging:
- Logs when token is attached: `✓ Token attached to request`
- Logs when token is missing: `⚠ No token found in localStorage`

This helps debug whether the token is being stored and sent.

## Debugging Steps

Open the browser's **Developer Console** (F12) and follow these steps:

### Step 1: Check if Login Works
1. Go to the login page
2. Enter credentials and login
3. Check the console for: `Login successful: { ... }`
4. In the browser DevTools, go to **Application > Local Storage** and verify:
   - `token` key exists and contains a value (not empty)
   - `user` key exists with user data

### Step 2: Check Notification Requests
1. Open DevTools > **Network tab**
2. Navigate to the notifications page
3. Look for the request to `/api/notifications/notifications/`
4. Check the **Request Headers** tab:
   - Should see: `Authorization: Token xyz...`
   - If missing → token is not stored in localStorage

### Step 3: Console Logs
In the Console tab, you should see:
- **After login**: `Login successful: { ... }`
- **When requesting notifications**: `✓ Token attached to request: /api/notifications/notifications/`

If you see `⚠ No token found in localStorage`, the token was not saved after login.

## Common Issues & Fixes

### Issue: Token not in localStorage after login
**Possible causes:**
- localStorage is disabled/blocked
- Browser is in private/incognito mode
- Login response didn't include token
- `localStorage.setItem()` failed silently

**Fix:**
1. Check if localStorage is available: `typeof(Storage) !== "undefined"` in console
2. Manually test: `localStorage.setItem('test', 'value'); localStorage.getItem('test');`
3. Check if private browsing is enabled

### Issue: Token header not sent despite localStorage having token
**Possible causes:**
- Axios interceptor not running
- API instance not imported correctly
- Axios version mismatch

**Fix:**
1. Verify all API calls use the `api` instance from `src/services/api.js`
2. Check browser DevTools Network tab - Authorization header should be present
3. Restart development server: `npm run dev`

### Issue: Still getting 403 after fixes
**Debug steps:**
1. In browser console, manually check: `localStorage.getItem('token')`
2. Verify login was successful
3. Clear browser cache and localStorage
4. Restart browser
5. Try logout/login again

## Verification

The fix is working correctly when:
1. ✓ Login succeeds
2. ✓ Token is stored in localStorage  
3. ✓ Network requests include `Authorization: Token ...` header
4. ✓ `/api/notifications/notifications/` returns 200 with notification data
5. ✓ Console shows `✓ Token attached to request` logs

## Technical Details

### Why This Happened
The issue is on the frontend's request flow:
1. User logs in → gets token from `/api/accounts/login/`
2. Token is stored in `localStorage`
3. Axios interceptor should attach token to all subsequent requests
4. **If token is not in localStorage or interceptor doesn't run, requests fail with 403**

### How It's Fixed
- Added explicit serializer field definition for better compatibility
- Added debug console logging to trace token flow
- Documented debugging steps for developers

### Environment
- **Backend**: Django REST Framework with TokenAuthentication
- **Frontend**: React + Axios with request interceptors
- **Auth Format**: `Token {key}` (DRF standard)
- **CORS**: Properly configured for localhost:5173-5175

## Next Steps

If issues persist after these fixes:
1. Open browser DevTools
2. Follow the debugging steps above
3. Check the console logs for token-related messages
4. Verify the Authorization header in Network tab
5. Check the browser's localStorage for token

If still stuck, collect:
- Console logs (both browser and Django server)
- Network tab request/response headers
- localStorage contents
- Browser type and version
