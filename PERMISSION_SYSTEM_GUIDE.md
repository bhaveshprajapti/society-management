# Society Management Platform - Permission System Guide

## Overview

The Society Management Platform now includes a comprehensive permission system with hierarchical user creation and approval workflows. This system ensures proper access control and maintains data security across different user roles.

## User Roles and Hierarchy

### Role Hierarchy
```
ADMIN (Super Admin)
├── SUB_ADMIN
    ├── SOCIETY_CHAIRMAN
        ├── MEMBER
        └── STAFF
```

### Role Permissions

#### ADMIN (Super Admin)
- Can create SUB_ADMIN users directly
- Can manage all users across all societies
- Can approve/reject any registration request
- Full system access

#### SUB_ADMIN
- Can create SOCIETY_CHAIRMAN users directly
- Can manage societies and their users
- Can approve SOCIETY_CHAIRMAN registration requests
- Cannot create ADMIN users

#### SOCIETY_CHAIRMAN
- Can create STAFF users directly for their society
- Can approve MEMBER and STAFF registration requests for their society
- Can manage their society's data and users
- Cannot create users for other societies

#### MEMBER
- Can create STAFF users (for their household)
- Can register themselves (requires approval)
- Can manage their own data and household staff
- Limited to their society's data

#### STAFF
- Can view assigned tasks and complaints
- Cannot create other users
- Limited access to relevant data only

## User Creation Methods

### 1. Direct User Creation (By Authorized Roles)
Authorized users can directly create users of specific roles without approval.

**Endpoint:** `POST /api/auth/create-user/`

**Who can create whom:**
- ADMIN → SUB_ADMIN
- SUB_ADMIN → SOCIETY_CHAIRMAN  
- SOCIETY_CHAIRMAN → STAFF (for their society)
- MEMBER → STAFF (for their household)

### 2. Registration Request (Self-Registration with Approval)
Users can submit registration requests that require approval from authorized personnel.

**Endpoint:** `POST /api/auth/register/`

**Approval Flow:**
- MEMBER registration → Approved by SOCIETY_CHAIRMAN or ADMIN
- STAFF registration → Approved by MEMBER (employer) or SOCIETY_CHAIRMAN

## API Endpoints

### Authentication & User Management

#### 1. User Registration (Self-Registration)
```bash
POST /api/auth/register/
Content-Type: application/json

{
    "first_name": "John",
    "last_name": "Doe", 
    "email": "john@example.com",
    "phone_number": "9876543210",
    "requested_role": "MEMBER",
    "society": 1,
    "flat": 1,
    "is_owner": true
}
```

#### 2. Direct User Creation
```bash
POST /api/auth/create-user/
Authorization: Bearer <access_token>
Content-Type: application/json

{
    "first_name": "Jane",
    "last_name": "Smith",
    "email": "jane@example.com", 
    "phone_number": "9876543211",
    "password": "SecurePass123",
    "password_confirm": "SecurePass123",
    "role": "SUB_ADMIN",
    "society": 1
}
```

#### 3. Get User Permissions
```bash
GET /api/auth/my-permissions/
Authorization: Bearer <access_token>
```

#### 4. Login
```bash
POST /api/auth/login/
Content-Type: application/json

{
    "phone_number": "9876543210",
    "password": "password123"
}
```

### Registration Request Management

#### 1. List Registration Requests
```bash
GET /api/registration-requests/
Authorization: Bearer <access_token>
```

#### 2. Approve Registration Request
```bash
POST /api/registration-requests/{id}/approve/
Authorization: Bearer <access_token>
```

#### 3. Reject Registration Request
```bash
POST /api/registration-requests/{id}/reject/
Authorization: Bearer <access_token>
Content-Type: application/json

{
    "reason": "Invalid documentation provided"
}
```

### User Management

#### 1. List Users (Role-based filtering)
```bash
GET /api/users/
Authorization: Bearer <access_token>
```

#### 2. Suspend User
```bash
POST /api/users/{id}/suspend/
Authorization: Bearer <access_token>
```

#### 3. Activate User
```bash
POST /api/users/{id}/activate/
Authorization: Bearer <access_token>
```

## Registration Workflows

### Member Registration Workflow

1. **User submits registration request**
   ```bash
   POST /api/auth/register/
   {
       "first_name": "Alice",
       "last_name": "Johnson",
       "email": "alice@example.com",
       "phone_number": "9876543212",
       "requested_role": "MEMBER",
       "society": 1,
       "flat": 2,
       "is_owner": false
   }
   ```

2. **Society Chairman reviews request**
   ```bash
   GET /api/registration-requests/
   # Shows pending requests for their society
   ```

3. **Society Chairman approves/rejects**
   ```bash
   POST /api/registration-requests/1/approve/
   # Creates user account and assigns flat
   ```

### Staff Registration Workflow

1. **Staff submits registration request**
   ```bash
   POST /api/auth/register/
   {
       "first_name": "Bob",
       "last_name": "Worker",
       "email": "bob@example.com",
       "phone_number": "9876543213",
       "requested_role": "STAFF",
       "society": 1,
       "employer": 5
   }
   ```

2. **Member (employer) or Society Chairman approves**
   ```bash
   POST /api/registration-requests/2/approve/
   ```

## Security Features

### 1. Role-Based Access Control
- Each endpoint checks user permissions
- Users can only access data relevant to their role
- Hierarchical permission inheritance

### 2. Approval Workflows
- Self-registration requires approval
- Multiple approval levels based on role
- Audit trail for all user creation/approval actions

### 3. Data Isolation
- Society-based data segregation
- Users can only see data from their society
- Staff can only see assigned tasks

### 4. Status Management
- User status tracking (PENDING, APPROVED, REJECTED, SUSPENDED)
- Ability to suspend/activate users
- Approval history maintenance

## Error Handling

### Common Error Responses

#### 403 Forbidden - Insufficient Permissions
```json
{
    "error": "You do not have permission to create SUB_ADMIN users"
}
```

#### 400 Bad Request - Invalid Data
```json
{
    "error": "Only pending requests can be approved"
}
```

#### 400 Bad Request - Validation Error
```json
{
    "phone_number": ["User with this phone number already exists."]
}
```

## Best Practices

### 1. User Creation
- Always use direct creation for immediate access needs
- Use registration requests for self-service scenarios
- Validate society membership before creating users

### 2. Permission Checks
- Always check user permissions before sensitive operations
- Use role-based filtering for data access
- Implement proper error handling for permission denials

### 3. Approval Management
- Review registration requests promptly
- Provide clear rejection reasons
- Maintain audit trails for compliance

### 4. Security
- Use strong passwords for direct user creation
- Implement proper session management
- Regular permission audits

## Testing the Permission System

### 1. Create Test Hierarchy
```bash
# 1. Create Admin (via Django admin or management command)
# 2. Admin creates Sub-Admin
POST /api/auth/create-user/ (as Admin)

# 3. Sub-Admin creates Society Chairman
POST /api/auth/create-user/ (as Sub-Admin)

# 4. Test member registration
POST /api/auth/register/ (as anonymous user)

# 5. Society Chairman approves member
POST /api/registration-requests/1/approve/ (as Society Chairman)
```

### 2. Test Permission Boundaries
```bash
# Try unauthorized actions (should fail)
POST /api/auth/create-user/ (Member trying to create Admin)
POST /api/registration-requests/1/approve/ (Member trying to approve outside their society)
```

### 3. Test Data Access
```bash
# Verify role-based data filtering
GET /api/users/ (as different roles)
GET /api/registration-requests/ (as different roles)
```

This permission system provides a robust foundation for managing user access and maintaining security across the Society Management Platform.