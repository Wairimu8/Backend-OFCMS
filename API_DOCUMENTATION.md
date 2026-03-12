# Backend Orphanage Management System - API Documentation

## Base URL
```
http://127.0.0.1:8000/api
```

## Authentication
All endpoints (except `/accounts/login` and `/accounts/register`) require token authentication.

### Get Token (Token Auth)
```bash
curl -X POST http://127.0.0.1:8000/api/accounts/token-auth/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "your_username",
    "password": "your_password"
  }'
```

Response:
```json
{"token": "abc123token"}
```

---

## Authentication Endpoints

### 1. Register User
**POST** `/accounts/register/`

```bash
curl -X POST http://127.0.0.1:8000/api/accounts/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "social_worker1",
    "password": "secure_password",
    "email": "worker@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "role": "social_worker"
  }'
```

**Roles available:**
- `orphanage_admin` - Orphanage administrator; has access to child records, documents, and placement request actions but **cannot** view or modify follow-up visits, welfare assessments, or social-worker reports
- `social_worker` - Can schedule visits, create assessments, upload documents
- `dcs_officer` - Can review and approve placement requests and may interact with follow-up visits

---

### 2. Login User
**POST** `/accounts/login/`

```bash
curl -X POST http://127.0.0.1:8000/api/accounts/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "social_worker1",
    "password": "secure_password"
  }'
```

Response:
```json
{
  "token": "abc123def456",
  "user": {
    "id": 1,
    "username": "social_worker1",
    "first_name": "John",
    "last_name": "Doe",
    "email": "worker@example.com"
  }
}
```

---

## Placements Endpoints

### 3. Create Placement Request
**POST** `/placements/requests/`

**Required Role:** `orphanage_admin`

```bash
TOKEN="your_token_here"

curl -X POST http://127.0.0.1:8000/api/placements/requests/ \
  -H "Authorization: Token $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "child": 1,
    "family": 2,
    "status": "Pending"
  }'
```

### 4. Approve Placement Request
**PATCH** `/placements/requests/{id}/`

**Required Role:** `dcs_officer`

```bash
TOKEN="your_token_here"

curl -X PATCH http://127.0.0.1:8000/api/placements/requests/1/ \
  -H "Authorization: Token $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "Approved"
  }'
```

### 5. Create Foster Family
**POST** `/placements/families/`

**Required Role:** `orphanage_admin`

```bash
TOKEN="your_token_here"

curl -X POST http://127.0.0.1:8000/api/placements/families/ \
  -H "Authorization: Token $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "family_name": "Smith Family",
    "address": "123 Main Street",
    "phone": "0712345678",
    "email": "smith@example.com",
    "primary_contact": "Jane Smith",
    "approved": false
  }'
```

---

## Follow-up Monitoring Endpoints

### 6. Schedule Follow-up Visit
**POST** `/followups/visits/`

**Required Role:** `social_worker` or `dcs_officer`

> **Note:** orphanage administrators are not permitted to schedule or view follow-up visits.

```bash
TOKEN="your_token_here"

curl -X POST http://127.0.0.1:8000/api/followups/visits/ \
  -H "Authorization: Token $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "child": 1,
    "scheduled_date": "2026-03-15",
    "notes": "First welfare check"
  }'
```

### 7. Mark Visit as Completed
**POST** `/followups/visits/{id}/mark_completed/`

**Required Role:** `social_worker` or `dcs_officer`

> **Note:** this action is intentionally blocked for orphanage administrators.

```bash
TOKEN="your_token_here"

curl -X POST http://127.0.0.1:8000/api/followups/visits/1/mark_completed/ \
  -H "Authorization: Token $TOKEN"
```

### 8. Create Welfare Assessment
**POST** `/followups/assessments/`

**Required Role:** `social_worker` or `dcs_officer`

```bash
TOKEN="your_token_here"

curl -X POST http://127.0.0.1:8000/api/followups/assessments/ \
  -H "Authorization: Token $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "visit": 1,
    "assessment_date": "2026-03-15",
    "summary": "Child is healthy and happy in placement. Family provides good care.",
    "recommendations": "Continue monitoring. Schedule next visit in 3 months."
  }'
```

---

## Child Records Endpoints

### 9. Create Child Record
**POST** `/childplacement/api/children/`

**Required Role:** `orphanage_admin`

```bash
TOKEN="your_token_here"

curl -X POST http://127.0.0.1:8000/childplacement/api/children/ \
  -H "Authorization: Token $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Alice",
    "last_name": "Lee",
    "date_of_birth": "2015-05-20",
    "gender": "F",
    "registration_number": "CH003",
    "status": "Active"
  }'
```

### 10. Update Child Record
**PATCH** `/childplacement/api/children/{id}/`

**Required Role:** `orphanage_admin`

```bash
TOKEN="your_token_here"

curl -X PATCH http://127.0.0.1:8000/childplacement/api/children/1/ \
  -H "Authorization: Token $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "Placed",
    "placement_date": "2026-02-14"
  }'
```

### 11. Get List of Children
**GET** `/childplacement/api/children/`

```bash
TOKEN="your_token_here"

curl -X GET http://127.0.0.1:8000/childplacement/api/children/ \
  -H "Authorization: Token $TOKEN"
```

### 12. Get Child Details
**GET** `/childplacement/api/children/{id}/`

```bash
TOKEN="your_token_here"

curl -X GET http://127.0.0.1:8000/childplacement/api/children/1/ \
  -H "Authorization: Token $TOKEN"
```

---

## Running Tests

```bash
# Run all tests
python manage.py test

# Run specific app tests
python manage.py test accounts.tests.AuthAPITestCase
python manage.py test placements.tests.PlacementAPITestCase
python manage.py test followups.tests.FollowUpAPITestCase

# Run with verbose output
python manage.py test --verbosity 2
```

---

## Postman Collection Example

### Step 1: Register Admin User
- **Method:** POST
- **URL:** `{{base_url}}/accounts/register/`
- **Body (JSON):**
```json
{
  "username": "admin1",
  "password": "admin123",
  "email": "admin@example.com",
  "first_name": "Admin",
  "last_name": "User",
  "role": "orphanage_admin"
}
```

### Step 2: Login
- **Method:** POST
- **URL:** `{{base_url}}/accounts/login/`
- **Body (JSON):**
```json
{
  "username": "admin1",
  "password": "admin123"
}
```
**Save the token from response as `{{token}}`**

### Step 3: Create Foster Family
- **Method:** POST
- **URL:** `{{base_url}}/placements/families/`
- **Headers:** `Authorization: Token {{token}}`
- **Body (JSON):**
```json
{
  "family_name": "Johnson Family",
  "address": "456 Oak Ave",
  "phone": "0787654321",
  "email": "johnson@example.com"
}
```

### Step 4: Create Child
- **Method:** POST
- **URL:** `{{base_url}}/childplacement/api/children/`
- **Headers:** `Authorization: Token {{token}}`
- **Body (JSON):**
```json
{
  "first_name": "Michael",
  "last_name": "Brown",
  "date_of_birth": "2014-07-10",
  "gender": "M",
  "registration_number": "CH004",
  "status": "Active"
}
```

### Step 5: Create Placement Request
- **Method:** POST
- **URL:** `{{base_url}}/placements/requests/`
- **Headers:** `Authorization: Token {{token}}`
- **Body (JSON):**
```json
{
  "child": 1,
  "family": 1
}
```

---

## Error Responses

### 403 Forbidden (Permission Denied)
```json
{
  "detail": "Only Admin can create foster families"
}
```

### 400 Bad Request
```json
{
  "detail": "username and password required"
}
```

### 401 Unauthorized
```json
{
  "detail": "Invalid token."
}
```

---

## Notes
- All timestamps are in UTC
- Dates should be in `YYYY-MM-DD` format
- Token authentication uses the format: `Authorization: Token <token>`
- Session authentication is also available for browser-based requests
