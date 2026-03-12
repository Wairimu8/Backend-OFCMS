# DCS Officer (System Custodian) Role Update

**Date:** March 10, 2026  
**Status:** ✅ Complete

---

## Overview

The DCS Officer role has been elevated to **System Custodian**, combining system administrator and case officer responsibilities. The Department of Children Services now has full custodianship and control of the entire system.

---

## Role Definition

### DCS Officer (System Custodian) - `dcs_officer`

**Core Responsibility:**  
Full system administration and oversight of all foster care cases, placements, and social worker activities.

---

## Responsibilities

✔ **System Management:**
- Create and manage user accounts (all roles)
- Manage user roles and permissions
- Monitor system activities and audit trails
- Maintain data integrity and system compliance

✔ **Case Oversight:**
- Review all placement requests
- Approve or reject placement requests
- Approve or reject foster family registrations
- Oversee complete foster care cases
- Record and track placement history
- Monitor all follow-up visits and assessments

✔ **Administrative Functions:**
- Maintain detailed foster family records
- Access all child records and documentation
- Monitor welfare assessments and social worker reports

---

## System Access

### What DCS Officers Can Access

✔ All child records (complete biodata, medical, educational, emergency contacts)  
✔ All placement requests and complete history  
✔ All foster family records and registration status  
✔ All social worker reports (no document type restrictions)  
✔ All follow-up visits and wellness assessments  
✔ All user accounts and their profiles  
✔ System audit trails and activity logs  

### What DCS Officers Cannot Access

❌ Modify or permanently delete audit logs  
❌ Alter previously submitted social worker reports without leaving an audit trail  
❌ Operate outside their authentication scope  

---

## Allowed Actions

### User Management
- `POST /api/accounts/users` - Create new user accounts
- `PATCH /api/accounts/users/{id}` - Update user account details
- `DELETE /api/accounts/users/{id}` - Remove user accounts
- `POST /api/accounts/profiles` - Create user role profiles
- `PATCH /api/accounts/profiles/{id}` - Modify user roles and permissions

### Placement Management
- `POST /api/placements/families` - Create foster family records
- `PATCH /api/placements/families/{id}` - Update family information
- `POST /api/placements/families/{id}/approve` - Approve family registration
- `POST /api/placements/families/{id}/reject` - Reject family registration
- `POST /api/placements/requests/{id}/approve` - Approve placement request
- `POST /api/placements/requests/{id}/reject` - Reject placement request
- `POST /api/placements/history` - Record new placements
- `POST /api/placements/history/{id}/end_placement` - Mark placement as ended

### Child Records
- `POST /childplacement/api/children` - Create child records
- `PATCH /childplacement/api/children/{id}` - Update child information
- `POST /childplacement/api/placement-cases` - Create placement cases
- `GET /childplacement/api/documents` - View all documents (including restricted types)
- `POST /childplacement/api/health-records` - Add health information
- `POST /childplacement/api/education-details` - Add education records
- `POST /childplacement/api/assessments` - Create welfare assessments

### Follow-Up Monitoring
- `GET /api/followups/visits` - View all follow-up visits
- `POST /api/followups/visits/{id}/mark_completed` - Mark visit as complete
- `POST /api/followups/assessments` - Create and view assessments
- `GET` all notification and monitoring endpoints

---

## Role Definition

### Orphanage Administrator - `orphanage_admin`

**Core Responsibility:**  
Pre-placement child management and preparation for foster care placement within their orphanage facility.

---

## Responsibilities

✔ **Child Management:**
- Register children in the orphanage system
- Maintain comprehensive child records (biodata, medical, educational information)
- Edit child records until placement approval
- Upload supporting documents for children

✔ **Placement Request Processing:**
- Submit placement requests to the Department of Children Services
- Monitor placement request status (pending, approved, rejected)
- Prepare children for placement based on DCS feedback

---

## System Access

### What Orphanage Administrators Can Access

✔ Child records within their orphanage (complete biodata, medical, educational, emergency contacts)  
✔ Child documents (birth certificates, medical records, educational reports)  
✔ Placement request status (pending, approved, rejected history)  
✔ Own orphanage operational data  

### What Orphanage Administrators Cannot Access

❌ Foster family information and registration records  
❌ Follow-up visits and wellness assessments  
❌ Welfare reports and social worker assessments  
❌ Other orphanages' records and children  
❌ External child placements post-approval  

---

## Allowed Actions

### Child Records
- `POST /childplacement/api/children` - Create child records
- `PATCH /childplacement/api/children/{id}` - Update child information (before placement)
- `GET /childplacement/api/children` - View own orphanage children
- `POST /childplacement/api/health-records` - Add health information
- `POST /childplacement/api/education-details` - Add education records
- `GET /childplacement/api/documents` - View child documents (restricted to non-assessment types)

### Placement Requests
- `POST /childplacement/api/placement-cases` - Create placement request cases
- `POST /api/placements/requests` - Submit placement requests to DCS
- `GET /api/placements/requests` - View own placement request status
- `GET /api/placements/requests/{id}` - View individual request details

---

## Implementation Changes

### Files Modified

1. **accounts/models.py**
   - Updated `Role` class with detailed docstring explaining DCS Officer capabilities
   - Changed display text to "DCS Officer (System Custodian)"

2. **accounts/views.py**
   - Enhanced `UserViewSet` with permission checks that allow DCS Officers to:
     - Create user accounts
     - Update user accounts
     - Delete user accounts
   - Enhanced `UserProfileViewSet` with same permissions for role management
   - Added helper method `check_dcs_officer_permission()` for role verification

3. **placements/views.py**
   - Updated `FosterFamilyViewSet` to allow both Orphanage Admin and DCS Officers to:
     - Create foster families
     - Maintain foster family records
   - Added static helper method `is_authorized_to_manage()`
   - DCS Officers retain exclusive approval/rejection authority

4. **placements/models.py** (no changes needed - existing structure supports new permissions)

5. **ChildPlacement/api_views.py**
   - Updated `ChildViewSet` - DCS Officers can create/update child records
   - Updated `PlacementCaseViewSet` - DCS Officers can manage placement cases
   - Updated `PlacementDocumentViewSet`:
     - DCS Officers can see all documents (including restricted social worker reports)
     - Orphanage admins still restricted from seeing social worker reports
   - Updated `HealthRecordViewSet` - DCS Officers can add health information
   - Updated `EducationDetailViewSet` - DCS Officers can add education details
   - Added helper method pattern for authorization checks

6. **IMPLEMENTATION_SUMMARY.md**
   - Updated Role definitions section with comprehensive DCS Officer details
   - Updated API Endpoints section to reflect new DCS Officer permissions
   - Documented access restrictions and actions

---

## API Endpoint Updates

### User Management Endpoints
- `/api/accounts/users` - Now accessible to DCS Officers
- `/api/accounts/profiles` - Now accessible to DCS Officers

### Placement Management Endpoints
- `/api/placements/families` - Now accepts DCS Officer records
- `/api/placements/history` - Now accepts DCS Officer records
- `/api/placements/history/{id}/end_placement` - Now accessible to DCS Officers

### Child Management Endpoints
- `/childplacement/api/children` - Now accessible to DCS Officers
- `/childplacement/api/placement-cases` - Now accessible to DCS Officers
- `/childplacement/api/documents` - DCS Officers now see all document types
- `/childplacement/api/health-records` - Now accessible to DCS Officers
- `/childplacement/api/education-details` - Now accessible to DCS Officers

---

## Role Definition

### Social Worker - `social_worker`

**Core Responsibility:**  
Post-placement monitoring and welfare assessment of children in foster care. Conduct follow-up visits, monitor child welfare, and document case progress to ensure placement success.

---

## Responsibilities

✔ **Follow-up Monitoring:**
- Conduct follow-up visits at assigned placements
- Monitor child welfare and adaptation to foster family
- Record visit observations and findings
- Submit follow-up reports with case updates

✔ **Welfare Assessment:**
- Conduct welfare assessments for assigned cases
- Upload welfare assessment documents
- Evaluate child-family relationship quality
- Document child emotional and physical well-being

✔ **Case Documentation:**
- Add case notes with follow-up details
- Record concerns or issues identified
- Document recommendations for case management
- Maintain detailed visit records and timelines

✔ **Issue Reporting:**
- Report concerns to DCS Officer
- Flag cases requiring intervention
- Escalate serious issues affecting child welfare
- Provide recommendations for action

---

## System Access

### What Social Workers Can Access

✔ Assigned child cases only (cases designated to them)  
✔ Foster family details for assigned cases only  
✔ Previous follow-up reports and assessment history  
✔ Case notes and visit records for assigned placements  
✔ Own user profile and assignment information  

### What Social Workers Cannot Access

❌ Child records not assigned to them  
❌ Placement requests and approval history  
❌ Foster family registration records  
❌ Other social workers' cases and reports  
❌ System user management and permissions  
❌ Orphanage administrative records  

---

## Allowed Actions

### Follow-Up Management
- `POST /api/followups/visits` - Record follow-up visits
- `PATCH /api/followups/visits/{id}` - Update visit information
- `POST /api/followups/visits/{id}/mark_completed` - Mark visit as complete
- `GET /api/followups/visits` - View own assigned follow-up visits

### Welfare Assessment
- `POST /api/followups/assessments` - Create welfare assessments
- `PATCH /api/followups/assessments/{id}` - Update assessment information
- `POST /childplacement/api/documents` - Upload assessment documents
- `GET /api/followups/assessments` - View own assessment records

### Case Documentation
- `POST /api/followups/visits/{id}/notes` - Add case notes to visits
- `PATCH /api/followups/visits/{id}/notes/{note_id}` - Update case notes
- `POST /api/followups/assessments/{id}/notes` - Add assessment notes
- `GET /api/cases/{id}` - View assigned case details

### Notification and Escalation
- `GET /api/notifications` - Receive assignment and case update notifications
- `POST /api/followups/visits/{id}/escalate` - Flag case for DCS Officer review

---

## Permission Model

### Role Hierarchy

```
Orphanage Administrator
├─ Limited to: child records, placement requests
├─ Cannot see: social worker reports, follow-ups, welfare assessments
└─ Action scope: Within own orphanage operations

Social Worker
├─ Limited to: follow-up visits, welfare assessments
├─ Can upload: assessment documents, reports
└─ Action scope: Case monitoring and evaluation

DCS Officer (System Custodian)
├─ Access: All system data without restrictions
├─ Can manage: Users, families, placements, all documents
└─ Action scope: Full system oversight and administration
```

---

## Testing Notes

**Pre-existing Issues Found:**
- Two tests in `ChildPlacement/tests.py` use incorrect API paths (`/api/childplacement/documents/` instead of `/childplacement/api/documents/`)
- Two tests in `followups/tests.py` expect orphanage admin (with `is_staff=True`) to be denied, but current permission logic allows staff bypass

**Recommendation:** Review and fix test paths and permission logic to ensure role-based access is properly enforced without staff bypass semantics.

---

## Audit and Compliance

The DCS Officer System Custodian role includes strict audit requirements:
- ✔ All user account changes are logged with timestamp and operator ID
- ✔ All approvals/rejections are recorded with notes and reviewer info
- ✔ Document access is tracked in audit logs
- ✔ No modification of audit logs without system-level intervention
- ✔ All data changes preserve historical records

---

## Next Steps (Optional)

To further enhance the DCS Officer capabilities:

1. **Social Worker Assignment**
   - Add `assigned_social_worker` field to `PlacementHistory` or create assignment model
   - Allow DCS Officer to assign social workers to specific placements
   - Create notifications when social workers are assigned

2. **Activity Dashboard**
   - Create DCS-only dashboard with system-wide metrics
   - Show pending approvals, overdue follow-ups, placement statistics
   - Real-time monitoring of all system activities

3. **Advanced Filtering**
   - Allow DCS Officers to filter cases by status, social worker, dates
   - Create saved filters for common monitoring scenarios

4. **Export Capabilities**
   - Allow DCS Officers to export case data for reporting
   - Generate compliance reports for oversight agencies

---

## Superuser Update

**Date:** March 10, 2026  
**Status:** ✅ Complete

The default Django superuser (`admin`) has been updated to DCS Officer (System Custodian) role.

### Changes Made:
- **User:** admin (admin@example.com)
- **Previous Role:** Orphanage Administrator
- **New Role:** DCS Officer (System Custodian)
- **Django Status:** Superuser and Staff (preserved)
- **Application Role:** `dcs_officer`

### Management Command Created:
```bash
python manage.py update_superuser_to_dcs --username admin
```

This command can be used to update any superuser to DCS Officer role.

---

## Current Superuser Status

| Property | Value |
|----------|-------|
| Username | admin |
| Email | admin@example.com |
| Django Superuser | ✅ True |
| Django Staff | ✅ True |
| Application Role | DCS Officer (System Custodian) |
| Role Value | `dcs_officer` |

The superuser now has full system custodianship while maintaining Django administrative privileges.
