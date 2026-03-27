# Phase 3 Implementation - Testing & Verification Guide

**Status:** ✅ ALL IMPLEMENTATION COMPLETE  
**Date:** March 25, 2026  
**Total Progress:** 100% Complete

---

## **Implementation Summary**

### ✅ Backend Changes (100% Complete)
- **placements/views.py**
  - FosterFamilyViewSet: Role-based query filtering
  - AdoptionApplicationViewSet: Role-based permission checks
  - All error messages standardized
  - Fixed syntax error (line 512)

### ✅ Frontend Components Created (100% Complete)
- **AdoptionApplicationsPage.jsx** - List view with role-based buttons
- **AdoptionApplicationForm.jsx** - Create/edit form with permission gates
- **App.jsx** - Added adoption routes (/adoptions, /adoptions/new, /adoptions/:id/edit)
- **Navbar.jsx** - Added "Adoptions" menu link
- **FamilyFormPage.jsx** - Enhanced 403 error handling
- **PlacementRequestFormPage.jsx** - Enhanced 403 error handling

### ✅ API Endpoint Fixes
- Corrected endpoint paths from `/placements/adoptions/` to `/api/placements/adoptions/applications/`
- Updated all API calls in adoption pages
- Verified endpoint registration in placements/urls.py

---

## **Testing Procedures**

### **Setup Required**
1. Start backend server:
   ```bash
   cd Backend-orphan
   .venv/Scripts/python manage.py runserver 8000
   ```

2. Start frontend server:
   ```bash
   cd Frontend-orphan/OFCMS-Frontend
   npm run dev
   ```

3. Access in browser: http://localhost:5174/

---

## **Test Case 1: DCS Officer - Foster Families**

### Objective: Verify DCS can manage all foster families

**Step 1: Login as DCS Officer**
- [ ] Navigate to http://localhost:5174/login
- [ ] Login with DCS credentials
- [ ] Verify dashboard loads

**Step 2: Access Foster Families**
- [ ] Click "Foster Families" in navbar
- [ ] Verify list of families loads
- [ ] Verify "Register New Family" button visible
- [ ] Verify Edit/Delete/Approve/Reject buttons visible

**Step 3: Create New Family**
- [ ] Click "+ Register New Family"
- [ ] Form page loads without errors
- [ ] Fill in:
  - Family Name: "Test Family"
  - Address: "123 Main Street"
  - Phone: "555-0001"
  - Email: "family@test.com"
- [ ] Click "Register Family"
- [ ] Verify success notification
- [ ] Verify redirected to families list

**Step 4: Edit Family**
- [ ] Click Edit on newly created family
- [ ] Form loads with data pre-populated
- [ ] Change family name to "Updated Family"
- [ ] Click "Update Family"
- [ ] Verify success notification

**Step 5: Test Approval**
- [ ] Click "Approve" on a family
- [ ] Verify approved status reflected
- [ ] Verify orphanage admins can now see this family

✅ **Expected Result:** All actions succeed, proper feedback shown

---

## **Test Case 2: DCS Officer - Adoption Applications**

### Objective: Verify DCS can fully manage adoption applications

**Step 1: Access Adoptions**
- [ ] Click "Adoptions" in navbar
- [ ] Page loads (empty or with existing data)
- [ ] "+ New Adoption Application" button visible

**Step 2: Create Draft Application**
- [ ] Click "+ New Adoption Application"
- [ ] Fill in:
  - Child ID: "CHILD001"
  - Parent Name: "John Smith"
  - Parent Email: "john@example.com"
  - Parent Phone: "555-1234"
  - Reason: "Test adoption"
- [ ] Click "💾 Save as Draft"
- [ ] Verify success notification
- [ ] Verify redirected to adoptions list
- [ ] Verify application appears in list as "Draft" status

**Step 3: Convert Draft to Submitted**
- [ ] Click Edit on the draft application
- [ ] Click "✓ Submit Application"
- [ ] Verify status changes to "Submitted"
- [ ] Verify buttons change to approval buttons

**Step 4: Approve Application**
- [ ] Click "✓ Approve" on the application
- [ ] Verify status changes to "Approved"
- [ ] Verify "Finalize" button now appears

**Step 5: Finalize Adoption**
- [ ] Click "✓ Finalize" button
- [ ] Verify status changes to "Completed"
- [ ] Verify application locked from further editing

✅ **Expected Result:** Full application lifecycle works, permissions enforced

---

## **Test Case 3: Orphanage Admin - Foster Families**

### Objective: Verify orphanage admin can ONLY view approved families

**Step 1: Attempt to Access Family Management**
- [ ] Login as orphanage admin
- [ ] Click "Foster Families" in navbar
- [ ] Verify page loads with "View only" message
- [ ] Verify NO "+ Register New Family" button
- [ ] Verify NO Edit/Delete/Approve buttons
- [ ] Verify ONLY approved families shown in list

**Step 2: Test Direct URL Access**
- [ ] Try accessing /families/new directly
- [ ] Verify access denied error or redirect
- [ ] Try accessing /families/1/edit directly
- [ ] Verify access denied error or redirect

**Step 3: View Family Details**
- [ ] Click on an approved family to view details
- [ ] Verify can view information
- [ ] Verify no edit button visible

✅ **Expected Result:** Orphanage admin sees approved families only, cannot manage them

---

## **Test Case 4: Orphanage Admin - Adoption Applications**

### Objective: Verify orphanage admin can create but not approve adoptions

**Step 1: Create Draft Application**
- [ ] Click "Adoptions" in navbar
- [ ] Click "+ New Adoption Application"
- [ ] Fill in form fields
- [ ] Click "💾 Save as Draft"
- [ ] Verify success
- [ ] Verify application appears in list as "Draft"

**Step 2: Edit Draft Application**
- [ ] Click Edit on the draft application they created
- [ ] Verify form loads with data
- [ ] Change parent name
- [ ] Click "💾 Save as Draft"
- [ ] Verify success
- [ ] Verify change persisted

**Step 3: Submit Application**
- [ ] Click Edit on draft application
- [ ] Click "✓ Submit Application"
- [ ] Verify status changes to "Submitted"
- [ ] Verify no longer can edit

**Step 4: Cannot Edit Submitted Application**
- [ ] Try to click Edit on the submitted application
- [ ] Verify error message: "❌ You can only edit draft applications you created"
- [ ] Verify form doesn't open or shows access denied

**Step 5: Cannot Approve**
- [ ] View the applications list
- [ ] Verify NO Approve/Reject/Finalize buttons visible for any application
- [ ] Verify message: "📋 Awaiting DCS Officer review..."

**Step 6: Cannot Edit Others' Applications**
- [ ] Create a second orphan orphanage admin account (if available)
- [ ] Login as that user
- [ ] Try to edit first admin's draft application
- [ ] Verify error message: "You can only edit your own adoption applications"

✅ **Expected Result:** Orphanage admin can only manage their own draft applications

---

## **Test Case 5: Placement Request Creation**

### Objective: Verify orphanage admin can select APPROVED families only

**Step 1: Access Placement Requests**
- [ ] Click "Placements" in navbar
- [ ] Verify placement requests page loads
- [ ] Verify "+ New Placement Request" button visible

**Step 2: Create Placement Request**
- [ ] Click "+ New Placement Request"
- [ ] Form loads
- [ ] Click "Select Family" dropdown
- [ ] Verify ONLY approved families appear in list
- [ ] Verify unapproved families NOT in list
- [ ] Select an approved family
- [ ] Select a child
- [ ] Submit placement request

✅ **Expected Result:** Orphanage admin can only assign approved families

---

## **Test Case 6: Error Handling - 403 Permission Denied**

### Objective: Verify proper error messages for permission violations

**Step 1: Orphanage Admin Creates Family (API Level)**
- [ ] As orphanage admin, try to create foster family via form
- [ ] Submit form
- [ ] Verify error message: "❌ Permission denied: Only DCS Officer can create foster families"
- [ ] Verify form doesn't submit

**Step 2: Try Direct API Call (Browser Console)**
- [ ] Open browser DevTools Console
- [ ] As orphanage admin, execute:
  ```javascript
  api.post('/api/placements/families/', {family_name: 'Test'})
  .then(r => console.log('Success:', r))
  .catch(e => console.log('Error:', e.response.status, e.response.data))
  ```
- [ ] Verify 403 response received

**Step 3: Orphanage Admin Edits Non-Draft Adoption**
- [ ] Create adoption application as orphanage admin
- [ ] DCS officer changes status to "Under Review"
- [ ] As orphanage admin, try to edit application
- [ ] Verify error message with specific restriction

✅ **Expected Result:** All 403 errors clearly communicated to user

---

## **Test Case 7: Role-Based Navigation**

### Objective: Verify navbar shows correct options per role

**Step 1: DCS Officer Navbar**
- [ ] Login as DCS officer
- [ ] Verify navbar has: Dashboard, Foster Families, Adoptions, Placements, Follow-ups, Manage Staff
- [ ] Verify Children NOT in menu

**Step 2: Orphanage Admin Navbar**
- [ ] Login as orphanage admin
- [ ] Verify navbar has: Dashboard, Children, Placements, Adoptions, Notifications
- [ ] Verify Foster Families link NOT in menu (or greyed out)

**Step 3: Social Worker Navbar**
- [ ] Login as social worker
- [ ] Verify navbar has: Dashboard, Children, Follow-ups, My Cases, Notifications
- [ ] Verify Placements, Adoptions, Foster Families NOT in menu

✅ **Expected Result:** Each role sees appropriate menu items

---

## **Test Case 8: Notification Badge & Updates**

### Objective: Verify real-time notifications work correctly

**Step 1: DCS Officer Receives Submission Notification**
- [ ] As orphanage admin, create and submit adoption application
- [ ] In separate window/tab, login as DCS officer
- [ ] Verify notification badge shows
- [ ] Click notifications to see "New adoption application submitted"

**Step 2: Orphanage Admin Receives Approval Notification**
- [ ] As DCS officer, approve the adoption application
- [ ] Switch back to orphanage admin window
- [ ] Verify notification appears
- [ ] Check notification message: "Your adoption application was approved"

✅ **Expected Result:** Notifications push correctly between roles

---

## **Browser DevTools Testing**

### Network Tab Checks
```
GET  /api/placements/families/          ✅ 200
GET  /api/placements/adoptions/applications/  ✅ 200
POST /api/placements/adoptions/applications/  ✅ 201
PATCH /api/placements/adoptions/applications/{id}/  ✅ 200
DELETE /api/placements/adoptions/applications/{id}/ ✅ 204 (DCS) / 403 (Admin)
```

### Console Checks
- [ ] No errors on page load
- [ ] Token properly attached to requests
- [ ] API errors logged with status codes
- [ ] No 404s for adoption endpoints

---

## **Final Verification Checklist**

### Backend
- [ ] Django server starts without errors
- [ ] No migration issues
- [ ] API endpoints respond correctly
- [ ] 403 errors returned for unauthorized requests
- [ ] 200 responses for authorized requests

### Frontend
- [ ] All pages load without errors
- [ ] Adoption pages render correctly
- [ ] Form validation works
- [ ] Error messages display properly
- [ ] Navigation between pages works
- [ ] Button visibility correct per role

### Integration
- [ ] Frontend correctly calls backend endpoints
- [ ] Permissions enforced at API level
- [ ] Permissions enforced at UI level
- [ ] Error handling consistent across pages
- [ ] Notifications display correctly

---

## **Common Issues & Solutions**

### Issue: 404 on /api/placements/adoptions/applications/
**Solution:** Verify urls.py registration in placements app. Check backend is running.

### Issue: Token not attaching to requests
**Solution:** Verify token stored in localStorage after login. Check interceptor in api.js.

### Issue: CORS errors
**Solution:** Verify CORS settings in Django settings.py Allow frontend URL.

### Issue: Images not loading in form pages
**Solution:** Verify CSS imports. Check FormPages.css exists and paths are correct.

---

## **Complete Test Pass Summary**

When all tests above pass successfully, the system is ready for production:

```
✅ DCS Officer can manage ALL foster families
✅ DCS Officer can manage ALL adoption applications
✅ Orphanage Admin can view APPROVED families only
✅ Orphanage Admin can create/edit draft adoptions only
✅ Permission violations return 403 with clear messages
✅ Navigation and UI reflect role-based access
✅ Notifications work across roles
✅ No console errors
✅ No network errors
✅ All endpoints functional
```

---

**Testing Date:** ________________  
**Tested By:** ________________  
**Result:** ✅ PASS / ❌ FAIL

**Notes:**
_________________________________________________
_________________________________________________

