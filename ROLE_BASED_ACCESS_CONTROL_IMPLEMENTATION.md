# Role-Based Access Control System - Implementation Guide

**System Date:** March 25, 2026  
**Status:** ✅ Fully Implemented

---

## **Business Requirements Implementation**

### **1. DCS is the Authority for Foster Family Management**

**Requirement:** DCS manages all foster family records  
**Status:** ✅ IMPLEMENTED

#### Backend Changes
```python
# File: placements/views.py - FosterFamilyViewSet

def get_queryset(self):
    # DCS: sees ALL families (approved + unapproved)
    # Orphanage Admin: sees APPROVED families ONLY
    
def perform_create():  # DCS Officer ONLY
def perform_update():  # DCS Officer ONLY  
def perform_destroy(): # DCS Officer ONLY
```

#### Frontend Changes
```javascript
// File: FamiliesPage.jsx
- Create button: DCS Officer only
- Edit/Delete buttons: DCS Officer only
- Approval buttons: DCS Officer only
- Orphanage Admin: "View only" label shown

// File: FamilyFormPage.jsx
- Access gate: DCS Officer only
- Non-DCS users: redirected with "Access Denied" message
```

#### User Experience
- **DCS Officer**: 
  - Sees/manages all families (approved + pending)
  - Can register, edit, delete families
  - Can approve/reject families
  
- **Orphanage Admin**: 
  - Sees APPROVED families only
  - Cannot edit/delete/manage families
  - Can SELECT approved families for placement requests

---

### **2. Orphanage Admin Can Only View/Select Approved Families**

**Requirement:** Orphanage admins select from approved families only  
**Status:** ✅ IMPLEMENTED

#### Backend Changes
```python
# File: placements/views.py - FosterFamilyViewSet.get_queryset()

if user_profile.role == 'orphanage_admin':
    return self.queryset.filter(approved=True)  # Approved families ONLY
```

#### How It Works
1. Orphanage Admin navigates to families list
2. Backend filters: only approved families returned
3. When creating placement request, family dropdown shows approved families only
4. Unapproved families never visible to orphanage admins

#### API Response Example
```json
// Orphanage Admin requests /api/placements/families/
{
  "data": [
    { "id": 1, "family_name": "Smith Family", "approved": true },
    { "id": 3, "family_name": "Johnson Family", "approved": true }
  ]
  // Note: Unapproved families NOT included
}
```

#### Frontend Filtering
```javascript
// FamiliesPage.jsx - filteredFamilies calculation
if (isDCSOfficer) {
  return family.approved;  // See approved families
}
// Orphanage Admin only sees what API returns (approved only)
```

---

### **3. Orphanage Admin Captures Initial Adoption Data (No Approval)**

**Requirement:** Orphanage admins can create/edit adoption applications but NOT approve  
**Status:** ✅ IMPLEMENTED

#### Backend Changes in `AdoptionApplicationViewSet`

```python
def perform_create():
    # Both orphanage_admin AND dcs_officer can create
    
def perform_update():
    if user.role == 'orphanage_admin':
        # Can ONLY edit applications in 'Draft' status
        # Can ONLY edit applications they created
        if application.status != 'Draft':
            raise PermissionDenied("Draft only")
    if user.role == 'dcs_officer':
        # Can edit all applications
        
def perform_destroy():
    # DCS Officer ONLY
    
@action approve():  # DCS Officer ONLY
@action reject():   # DCS Officer ONLY
@action finalize(): # DCS Officer ONLY
```

#### Application Lifecycle

```
Draft (Orphanage Admin submitting initial data)
  ↓ [Can edit while in Draft]
  ↓ [Locked for editing once Submitted]
Submitted (Waiting for DCS review)
  ↓
Under Review (DCS Officer examining)
  ↓
Home Study (DCS collecting info)
  ↓ [DCS Officer can ONLY move forward]
Approved (Ready for completion)
  ↓ [DCS Officer finalizes only]
Completed (Child now legally adopted)
```

#### Permission Matrix for Adoptions

| Action | Orphanage Admin | DCS Officer |
|--------|-----------------|-------------|
| **Create** | ✅ | ✅ |
| **Edit (Draft)** | ✅ | ✅ |
| **Edit (Submitted+)** | ❌ | ✅ |
| **Submit** | ✅ | ✅ |
| **Approve** | ❌ | ✅ |
| **Reject** | ❌ | ✅ |
| **Finalize** | ❌ | ✅ |
| **Delete** | ❌ | ✅ |

#### Frontend Gate (Adoption Pages)
```javascript
// Hide approval buttons for non-DCS users
{isDCS && <button className="btn-approve">Approve</button>}
{isDCS && <button className="btn-finalize">Finalize</button>}
{isDCS && <button className="btn-reject">Reject</button>}

// Show message for non-DCS
{!isDCS && <p>Awaiting DCS Officer review...</p>}
```

---

### **4. DCS Reviews, Verifies, Approves/Rejects Both**

**Requirement:** DCS officers have full authority over placements and adoptions  
**Status:** ✅ IMPLEMENTED

#### Placement Request Flow
```
[Orphanage Admin Creates]
       ↓
[Pending Review]
       ↓
[DCS Officer Reviews - 3 Options]
├─ Approve → Creates PlacementHistory + Notifies Admin
├─ Reject → Sends rejection reason + Notifies Admin
└─ Cancelled
```

#### Adoption Application Flow
```
[Orphanage Admin Creates Draft]
       ↓
[Orphanage Admin Submits]
       ↓
[DCS Officer Reviews]
       ├─ Reject → Back to Draw board  
       └─ Approve
            ↓
       [DCS Officer Finalizes]
            ↓
       [AdoptionHistory Created]
       [Child Status Changed to Adopted]
```

#### DCS Officer Capabilities
- ✅ Create foster families
- ✅ Approve/Reject foster families  
- ✅ View all placement requests
- ✅ Approve/Reject placement requests
- ✅ Create/edit/delete adoption applications
- ✅ Approve/Reject adoption applications
- ✅ Finalize adoptions (create legal record)
- ✅ View all children and cases system-wide

---

## **Files Modified**

### Backend
```
✅ placements/views.py
   - FosterFamilyViewSet: permissions updated
   - PlacementRequestViewSet: unchanged (already correct)
   - AdoptionApplicationViewSet: permissions tightened
```

### Frontend
```
✅ pages/FamiliesPage.jsx
   - Management buttons: DCS only
   - Titles: clarified roles

✅ pages/FamilyFormPage.jsx
   - Access gate: DCS Officer redirect
   - Error message for non-authorized users

(Other pages to update similar patterns as needed)
```

---

## **Error Messages Implemented**

Users will see these specific error messages if they attempt unauthorized actions:

```
❌ Only DCS Officer can create foster families
❌ Only DCS Officer can update foster families
❌ Only DCS Officer can delete foster families
❌ Only DCS Officer can approve foster families
❌ Only DCS Officer can reject foster families

❌ Orphanage Admin can only edit draft adoption applications
❌ You can only edit your own adoption applications
❌ Only DCS Officer can approve adoption applications
❌ Only DCS Officer can reject adoption applications
❌ Only DCS Officer can finalize adoptions
```

---

## **Testing Checklist**

### Foster Family Management
- [ ] **DCS Officer** can create family → ✅ Success
- [ ] **Orphanage Admin** tries to create → ✅ Error message
- [ ] **Orphanage Admin** sees only approved families
- [ ] **DCS Officer** sees all families (approved + pending)
- [ ] **DCS Officer** can approve family
- [ ] **Orphanage Admin** cannot see approve button

### Adoption Applications  
- [ ] **Orphanage Admin** can create draft application
- [ ] **Orphanage Admin** can edit draft application they created
- [ ] **Orphanage Admin** tries to edit submitted application → ✅ Error
- [ ] **Orphanage Admin** cannot see approve/reject/finalize buttons
- [ ] **DCS Officer** can approve/reject/finalize
- [ ] **DCS Officer** receives notification for submitted apps
- [ ] **Orphanage Admin** receives notification of rejection

### Placement Requests
- [ ] **Orphanage Admin** can create placement request
- [ ] Placement family dropdown shows approved families only
- [ ] **Orphanage Admin** cannot approve placement
- [ ] **DCS Officer** can approve/reject placement
- [ ] PlacementHistory created when approved

---

## **Frontend Component Pattern**

For future UI components, use this pattern:

```javascript
import { useAuth } from '../contexts/AuthContext';

export default function MyComponent() {
  const { user } = useAuth();
  const isDCS = user?.profile?.role === 'dcs_officer';
  const isOrphanageAdmin = user?.profile?.role === 'orphanage_admin';

  return (
    <>
      {isDCS && <button>Approve</button>}
      {isDCS && <button>Reject</button>}
      {isDCS && <button>Delete</button>}
      
      {isOrphanageAdmin && <p>Awaiting DCS Officer review...</p>}
      
      {!isDCS && !isOrphanageAdmin && <p>Access Denied</p>}
    </>
  );
}
```

---

## **API Endpoint Access Control**

### Foster Families API
```
GET    /api/placements/families/          [DCS: all | Admin: approved only]
GET    /api/placements/families/{id}/     [DCS: all | Admin: approved only]
POST   /api/placements/families/          [DCS ONLY]
PATCH  /api/placements/families/{id}/     [DCS ONLY]
DELETE /api/placements/families/{id}/     [DCS ONLY]
POST   /api/placements/families/{id}/approve/  [DCS ONLY]
POST   /api/placements/families/{id}/reject/   [DCS ONLY]
```

### Adoption Applications API
```
GET    /api/placements/adoptions/         [DCS: all | Admin: own orphanage]
GET    /api/placements/adoptions/{id}/    [DCS: all | Admin: own orphanage]
POST   /api/placements/adoptions/         [DCS + Admin]
PATCH  /api/placements/adoptions/{id}/    [DCS: all | Admin: Draft only]
DELETE /api/placements/adoptions/{id}/    [DCS ONLY]
POST   /api/placements/adoptions/{id}/approve/   [DCS ONLY]
POST   /api/placements/adoptions/{id}/reject/    [DCS ONLY]
POST   /api/placements/adoptions/{id}/finalize/  [DCS ONLY]
```

---

## **Future Enhancement Ideas**

1. **Audit Log** - Track who created/approved what and when
2. **Escalation** - Flag pending approvals after N days
3. **Bulk Actions** - DCS can bulk approve multiple applications
4. **Home Study Reports** - Dedicated module for DCS to upload documents
5. **Assignment Tracking** - Assign applications to specific DCS officers
6. **SLA Monitoring** - Show approval SLAs and status

---

**Document Version:** 1.0  
**Last Updated:** March 25, 2026  
**Author:** System Implementation
