# Announcements Management API

This document describes the Announcements API endpoints for the High School Management System.

## Overview

The Announcements API provides a database-driven system for managing school announcements. Only authenticated teachers can create, update, and delete announcements. All users can view active announcements.

## Base URL

```
http://localhost:8000/announcements
```

## Authentication

All modifying operations (POST, PUT, DELETE) require teacher authentication via the `X-Username` header.

```
X-Username: <teacher_username>
```

The user must exist in the `teachers_collection` of the database.

## Endpoints

### 1. Get Active Announcements

Retrieve all currently active announcements (not date-filtered).

**Endpoint**: `GET /announcements`

**Authentication**: Not required

**Parameters**: None

**Response**:
```json
[
  {
    "id": "507f1f77bcf86cd799439011",
    "message": "Activity registration is open until the end of the month.",
    "start_date": "2026-12-12T00:00:00",
    "expiration_date": "2026-12-27T23:59:59",
    "created_by": "principal",
    "created_at": "2026-12-12T11:25:41"
  }
]
```

**Status Codes**:
- `200 OK`: Announcements returned successfully
- `500 Internal Server Error`: Database error

---

### 2. Get All Announcements (Admin)

Retrieve all announcements for management interface (requires authentication).

**Endpoint**: `GET /announcements/admin/all`

**Authentication**: Required (`X-Username` header)

**Parameters**: None

**Response**:
```json
[
  {
    "id": "507f1f77bcf86cd799439011",
    "message": "Activity registration is open until the end of the month.",
    "start_date": "2026-12-12T00:00:00",
    "expiration_date": "2026-12-27T23:59:59",
    "created_by": "principal",
    "created_at": "2026-12-12T11:25:41"
  }
]
```

**Status Codes**:
- `200 OK`: Announcements returned successfully
- `401 Unauthorized`: User not authenticated or not a valid teacher
- `500 Internal Server Error`: Database error

---

### 3. Create Announcement

Create a new announcement (requires authentication).

**Endpoint**: `POST /announcements`

**Authentication**: Required (`X-Username` header)

**Content-Type**: `application/json`

**Request Body**:
```json
{
  "message": "Activity registration is open until the end of the month. Don't lose your spot!",
  "expiration_date": "2026-12-27T23:59:59",
  "start_date": "2026-12-12T00:00:00"  // Optional
}
```

**Fields**:
- `message` (string, required): The announcement text content
- `expiration_date` (string, required): ISO 8601 datetime when announcement expires
- `start_date` (string, optional): ISO 8601 datetime when announcement becomes active. Defaults to now if omitted.

**Response**:
```json
{
  "message": "Announcement created successfully",
  "id": "507f1f77bcf86cd799439011"
}
```

**Status Codes**:
- `200 OK`: Announcement created successfully
- `400 Bad Request`: Invalid date format or start_date > expiration_date
- `401 Unauthorized`: User not authenticated or not a valid teacher

**Example**:
```bash
curl -X POST http://localhost:8000/announcements \
  -H "X-Username: principal" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Important announcement",
    "expiration_date": "2026-12-27T23:59:59",
    "start_date": "2026-12-12T00:00:00"
  }'
```

---

### 4. Update Announcement

Update an existing announcement (requires authentication).

**Endpoint**: `PUT /announcements/{announcement_id}`

**Authentication**: Required (`X-Username` header)

**Content-Type**: `application/json`

**Parameters**:
- `announcement_id` (path): The ID of the announcement to update

**Request Body** (all fields optional):
```json
{
  "message": "Updated message",
  "expiration_date": "2026-12-27T23:59:59",
  "start_date": "2026-12-12T00:00:00"
}
```

**Response**:
```json
{
  "message": "Announcement updated successfully"
}
```

**Status Codes**:
- `200 OK`: Announcement updated successfully
- `400 Bad Request`: No fields to update or invalid date format
- `401 Unauthorized`: User not authenticated or not a valid teacher
- `404 Not Found`: Announcement not found
- `500 Internal Server Error`: Database error

**Example**:
```bash
curl -X PUT http://localhost:8000/announcements/507f1f77bcf86cd799439011 \
  -H "X-Username: principal" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Updated announcement text"
  }'
```

---

### 5. Delete Announcement

Delete an announcement (requires authentication).

**Endpoint**: `DELETE /announcements/{announcement_id}`

**Authentication**: Required (`X-Username` header)

**Parameters**:
- `announcement_id` (path): The ID of the announcement to delete

**Response**:
```json
{
  "message": "Announcement deleted successfully"
}
```

**Status Codes**:
- `200 OK`: Announcement deleted successfully
- `401 Unauthorized`: User not authenticated or not a valid teacher
- `404 Not Found`: Announcement not found

**Example**:
```bash
curl -X DELETE http://localhost:8000/announcements/507f1f77bcf86cd799439011 \
  -H "X-Username: principal"
```

---

## Date Format

All dates must be in ISO 8601 format:

```
YYYY-MM-DDTHH:MM:SS
```

Examples:
- `2026-12-12T00:00:00` - December 12, 2026 at midnight
- `2026-12-27T23:59:59` - December 27, 2026 at 23:59:59
- `2026-12-12T14:30:00` - December 12, 2026 at 2:30 PM

## Date Filtering

Announcements are considered "active" when:

```
start_date <= current_time <= expiration_date
```

The `GET /announcements` endpoint only returns announcements that are currently active. The `GET /announcements/admin/all` endpoint returns all announcements regardless of date.

## Error Responses

All errors are returned as JSON with an HTTP status code and `detail` field:

```json
{
  "detail": "Authentication required"
}
```

Common error messages:
- `"Authentication required"` - X-Username header missing
- `"Invalid credentials"` - User not found or not a valid teacher
- `"Announcement not found"` - Requested announcement does not exist
- `"Invalid date format: ..."` - Date string cannot be parsed or start_date > expiration_date
- `"No fields to update"` - PUT request with no fields to update

## Security Considerations

1. **Authentication**: All modifying operations require the `X-Username` header
2. **User Verification**: The backend verifies the user exists in the teachers collection
3. **Date Validation**: Dates are validated on the server side
4. **Input Validation**: Pydantic models validate all request data

## Frontend Integration

The frontend implementation includes:

1. **Announcement Display**: Active announcements appear on the main page with styling
2. **Management Button**: Teachers see an "Announcements" button in the header
3. **Management Modal**: Modal dialog for creating, viewing, and deleting announcements
4. **Date Formatting**: User-friendly date display in the management interface
5. **Error Handling**: Clear error messages for failed operations

## Example Usage Scenarios

### Scenario 1: Display an announcement immediately

```bash
# Create announcement that starts now and expires in 1 week
curl -X POST http://localhost:8000/announcements \
  -H "X-Username: principal" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "School assembly tomorrow at 2 PM",
    "expiration_date": "2026-12-19T23:59:59"
  }'
```

### Scenario 2: Schedule an announcement for later

```bash
# Create announcement that starts on a specific date
curl -X POST http://localhost:8000/announcements \
  -H "X-Username: principal" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Holiday break starts December 20",
    "start_date": "2026-12-15T00:00:00",
    "expiration_date": "2026-12-31T23:59:59"
  }'
```

### Scenario 3: Update an announcement

```bash
# Change the message text
curl -X PUT http://localhost:8000/announcements/507f1f77bcf86cd799439011 \
  -H "X-Username: principal" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Updated: School assembly moved to 3 PM tomorrow"
  }'
```

### Scenario 4: Extend an announcement

```bash
# Change the expiration date
curl -X PUT http://localhost:8000/announcements/507f1f77bcf86cd799439011 \
  -H "X-Username: principal" \
  -H "Content-Type: application/json" \
  -d '{
    "expiration_date": "2026-12-31T23:59:59"
  }'
```

## Database Schema

Announcements are stored in MongoDB with the following structure:

```python
{
  "_id": ObjectId(),
  "id": "507f1f77bcf86cd799439011",
  "message": str,
  "start_date": str,  # ISO 8601 format
  "expiration_date": str,  # ISO 8601 format
  "created_by": str,  # Teacher username
  "created_at": str  # ISO 8601 format
}
```
