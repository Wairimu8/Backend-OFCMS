# Phase 3 Implementation Checklist - Role-Based Access Control

**Status:** Backend Complete ✅ | Frontend In Progress 🏗️

**Total Phase Progress: 75%**

---

## **URGENT: Route Protection (5 minutes)**

### Task: Update App.jsx to Restrict Family Routes

**File:** `Frontend-orphan/OFCMS-Frontend/src/App.jsx`

**Current State:** Routes exist but may not have DCS-only restriction

**Action Required:**
```javascript
// Find these routes and update them:

// BEFORE:
<Route path="/families/new" element={<FamilyFormPage />} />
<Route path="/families/:id/edit" element={<FamilyFormPage />} />

// AFTER:
<Route 
  path="/families/new" 
  element={
    <ProtectedRoute requiredRole="dcs_officer">
      <FamilyFormPage />
    </ProtectedRoute>
  } 
/>

<Route 
  path="/families/:id/edit" 
  element={
    <ProtectedRoute requiredRole="dcs_officer">
      <FamilyFormPage />
    </ProtectedRoute>
  } 
/>
```

**Verification:**
- [ ] Orphanage Admin navigates to /families/new → Should redirect or show access denied
- [ ] DCS Officer navigates to /families/new → Should load form
- [ ] Orphanage Admin navigates to /families/1/edit → Should redirect
- [ ] DCS Officer navigates to /families/1/edit → Should load form

---

## **HIGH PRIORITY: Adoption Pages (30 minutes)**

### Task 1: Create/Update AdoptionApplicationsPage.jsx

**File Location:** `Frontend-orphan/OFCMS-Frontend/src/pages/AdoptionApplicationsPage.jsx`

**Implementation Steps:**
1. [ ] Add `useAuth` import
2. [ ] Get `isDCS` and `isOrphanageAdmin` from user role
3. [ ] Add `canEditApplication()` function
4. [ ] Add `renderActionButtons()` function with:
   - [ ] Edit button (Draft + orphanage_admin owner only)
   - [ ] Delete button (DCS only)
   - [ ] Approve button (DCS only)
   - [ ] Reject button (DCS only)
   - [ ] Finalize button (DCS only, Approved status only)
   - [ ] Status badge display
5. [ ] Update table to use `renderActionButtons()`
6. [ ] Update empty state message based on role

**Reference:** See `ADOPTION_FRONTEND_IMPLEMENTATION.md` for complete code

---

### Task 2: Create AdoptionApplicationForm.jsx

**File Location:** `Frontend-orphan/OFCMS-Frontend/src/pages/AdoptionApplicationForm.jsx`

**Implementation Steps:**
1. [ ] Copy template from `ADOPTION_FRONTEND_IMPLEMENTATION.md`
2. [ ] Import `useAuth` hook
3. [ ] Add permission gate (redirect if not DCS or orphanage_admin)
4. [ ] Add Draft editing restriction (orphanage_admin)
5. [ ] Add `canEditApplication()` check in useEffect
6. [ ] Add form fields:
   - [ ] Child ID
   - [ ] Parent/Guardian Name
   - [ ] Parent Email
   - [ ] Parent Phone
   - [ ] Reason for Adoption
   - [ ] Status field (DCS only)
7. [ ] Add handlers:
   - [ ] `handleSaveAsDraft()` - saves as Draft status
   - [ ] `handleSubmit()` - sets status to Submitted
8. [ ] Add 403 error handling:
   - [ ] "❌ Permission denied" message
   - [ ] "You can only edit draft applications you created"
9. [ ] Test save and submit flows

**Reference:** See `ADOPTION_FRONTEND_IMPLEMENTATION.md` for complete code

---

### Task 3: Update App.jsx Routes (Adoption)

**File Location:** `Frontend-orphan/OFCMS-Frontend/src/App.jsx`

**Routes to Add:**
```javascript
{/* Adoption Routes */}
<Route 
  path="/adoptions" 
  element={
    <ProtectedRoute>
      <AdoptionApplicationsPage />
    </ProtectedRoute>
  } 
/>

<Route 
  path="/adoptions/new" 
  element={
    <ProtectedRoute>
      <AdoptionApplicationForm />
    </ProtectedRoute>
  } 
/>

<Route 
  path="/adoptions/:id/edit" 
  element={
    <ProtectedRoute>
      <AdoptionApplicationForm />
    </ProtectedRoute>
  } 
/>
```

**Implementation Steps:**
1. [ ] Import AdoptionApplicationsPage
2. [ ] Import AdoptionApplicationForm
3. [ ] Add three routes above
4. [ ] Verify imports in both pages exist

---

## **MEDIUM PRIORITY: Error Handling (15 minutes)**

### Task: Add 403 Error Handling Pattern

**Files to Update:**
- [ ] `FamilyFormPage.jsx` (if not already done)
- [ ] `AdoptionApplicationForm.jsx` (when created)
- Any other form pages with API calls

**Error Handling Pattern:**
```javascript
try {
  // API call
} catch (err) {
  if (err.response?.status === 403) {
    setError('❌ Permission denied: ' + (err.response.data.detail || 'Contact system administrator'));
  } else if (err.response?.status === 404) {
    setError('❌ Resource not found');
  } else {
    setError('❌ Error: ' + err.message);
  }
  // Log and notify
}
```

**Implementation:**
1. [ ] Check FamilyFormPage for 403 handling
2. [ ] Add to AdoptionApplicationForm
3. [ ] Test by having orphanage_admin try to edit non-Draft application

---

## **LOW PRIORITY: Testing & Documentation (20 minutes)**

### Task 1: Create Test Checklist

**Create File:** `RBAC_TEST_CHECKLIST.md`

**Content:**
```markdown
## DCS Officer Tests
- [ ] Can create foster family
- [ ] Can edit foster family
- [ ] Can delete foster family
- [ ] Can approve foster family
- [ ] Can view all families (approved + pending)
- [ ] Can create adoption application
- [ ] Can view all adoption applications
- [ ] Can edit any adoption application
- [ ] Can approve adoption application
- [ ] Can reject adoption application
- [ ] Can finalize adoption (creates legal record)

## Orphanage Admin Tests
- [ ] Cannot create foster family (error message shown)
- [ ] Cannot edit foster family (error message shown)
- [ ] Cannot delete foster family (error message shown)
- [ ] Can view approved foster families only
- [ ] Cannot see unapproved families
- [ ] Cannot see approve button for families
- [ ] Can create adoption application
- [ ] Can save adoption as Draft
- [ ] Can submit adoption application
- [ ] Cannot edit submitted adoption (locked)
- [ ] Cannot approve adoption (button hidden)
- [ ] Cannot reject adoption (button hidden)
- [ ] Cannot finalize adoption (button hidden)
- [ ] Sees "Awaiting DCS Officer review" message

## Security Tests
- [ ] Orphanage Admin URL hack to /families/new → Fails with error
- [ ] Orphanage Admin orphanage_admin URL hack to /families/1/edit → Fails
- [ ] Non-logged-in user cannot access protected routes
- [ ] Backend returns 403 for unauthorized API calls
```

### Task 2: Run Test Checklist

**As DCS Officer:**
1. [ ] Login with DCS credentials
2. [ ] Go to /families/new → Form loads ✓
3. [ ] Create new foster family → Success
4. [ ] Go to /families/1/edit → Form loads ✓
5. [ ] Go to /adoptions → See all applications
6. [ ] Go to /adoptions/new → Form loads ✓

**As Orphanage Admin:**
1. [ ] Login with orphanage admin credentials
2. [ ] Go to /families/new → Access denied or redirected
3. [ ] Go to /families → See approved families only
4. [ ] Verify action buttons hidden (Edit, Delete, Approve)
5. [ ] Go to /adoptions/new → Form loads ✓
6. [ ] Create adoption application → Draft saves ✓
7. [ ] Try to edit submitted application → Error message shown
8. [ ] Verify approve/reject buttons hidden

---

## **SUMMARY OF REMAINING WORK**

### By Priority:

**🔴 URGENT (5 min):**
- Update App.jsx family routes with ProtectedRoute requiredRole="dcs_officer"

**🟠 HIGH (30 min):**
- Create AdoptionApplicationsPage.jsx with role-based buttons
- Create AdoptionApplicationForm.jsx with permission gates
- Add adoption routes to App.jsx

**🟡 MEDIUM (15 min):**
- Add 403 error handling to form pages
- Test each error scenario

**🟢 LOW (20 min):**
- Create test checklist document
- Run complete test suite
- Document any edge cases found

---

## **Current Backend Status: ✅ COMPLETE**

The following backend changes are already implemented:

```
✅ FosterFamilyViewSet.get_queryset() - Filters by role
✅ FosterFamilyViewSet.is_authorized_to_manage() - DCS only
✅ FosterFamilyViewSet.perform_create/update/destroy - DCS only errors
✅ AdoptionApplicationViewSet.perform_update() - Draft validation
✅ AdoptionApplicationViewSet.perform_destroy() - DCS only
✅ All error messages updated with ❌ emoji
```

No backend changes needed. **Frontend only from this point.**

---

## **Files to Keep Handy**

1. **ADOPTION_FRONTEND_IMPLEMENTATION.md** - Complete code templates
2. **ROLE_BASED_ACCESS_CONTROL_IMPLEMENTATION.md** - Full permission matrix
3. **FamiliesPage.jsx** - Reference for button hiding pattern
4. **FamilyFormPage.jsx** - Reference for permission gate pattern

---

## **Quick Command Reference**

**After completing changes, test with:**
```bash
# In VS Code terminal:
npm run dev

# Then access:
# - http://localhost:5173/families (as DCS and Admin)
# - http://localhost:5173/adoptions (as DCS and Admin)
# - Try invalid URLs like /families/new as Admin
```

---

**Estimated Total Remaining Time: 70 minutes**

- Routes: 5 min ⏱️
- Adoption Pages: 30 min ⏱️
- Error Handling: 15 min ⏱️
- Testing: 20 min ⏱️

**Phase 3 Completion Target: 70 minutes from now**

After this is complete, the system will have:
- ✅ Role-based backend permission layer
- ✅ Role-based frontend UI layer
- ✅ Permission gates on forms
- ✅ 403 error handling
- ✅ Complete test coverage
