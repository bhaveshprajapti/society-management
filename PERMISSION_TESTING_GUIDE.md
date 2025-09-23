# Permission System Testing Guide

## Overview
This guide demonstrates how to test the comprehensive permission system where admins, sub-admins, and chairmen can add/remove permissions for users, and access is controlled based on these permissions.

## Key Features
1. **Hierarchical Permission Assignment**: Higher roles can assign permissions to lower roles
2. **Dynamic Access Control**: API access is controlled by user's effective permissions
3. **Permission Override**: Individual permissions can override role-based permissions
4. **Audit Trail**: All permission changes are tracked with who granted/revoked them

## Testing Scenarios

### 1. Create Test Users and Assign Permissions

#### Step 1: Login as Admin
```bash
POST /api/auth/login/
{
    "phone_number": "1234567890",
    "password": "admin123"
}
```

#### Step 2: Create Sub-Admin with Custom Permissions
```bash
POST /api/auth/create-user/
Authorization: Bearer <admin_token>
{
    "first_name": "Sub",
    "last_name": "Admin",
    "email": "subadmin@example.com",
    "phone_number": "1234567891",
    "password": "SubAdmin123",
    "password_confirm": "SubAdmin123",
    "role": "SUB_ADMIN",
    "permissions": ["manage_all_societies", "manage_billing", "approve_listings"]
}
```

#### Step 3: Create Society Chairman with Limited Permissions
```bash
POST /api/auth/create-user/
Authorization: Bearer <subadmin_token>
{
    "first_name": "Society",
    "last_name": "Chairman",
    "email": "chairman@example.com",
    "phone_number": "1234567892",
    "password": "Chairman123",
    "password_confirm": "Chairman123",
    "role": "SOCIETY_CHAIRMAN",
    "society": 1,
    "permissions": ["manage_society", "approve_members", "manage_notices"]
}
```

### 2. Test Permission Checking

#### Check User's Current Permissions
```bash
GET /api/auth/my-permissions/
Authorization: Bearer <user_token>
```

**Response:**
```json
{
    "user_id": 3,
    "role": "SOCIETY_CHAIRMAN",
    "society": "Green Valley Society",
    "role_permissions": ["manage_society", "approve_members", "manage_staff"],
    "individual_permissions": ["manage_notices"],
    "revoked_permissions": [],
    "effective_permissions": ["manage_society", "approve_members", "manage_staff", "manage_notices"],
    "can_create_roles": {
        "SUB_ADMIN": false,
        "SOCIETY_CHAIRMAN": false,
        "STAFF": true
    },
    "can_assign_permissions": true
}
```

#### Check Specific Permission
```bash
POST /api/auth/check-permission/
Authorization: Bearer <user_token>
{
    "permission": "manage_billing"
}
```

**Response:**
```json
{
    "user_id": 3,
    "permission": "manage_billing",
    "has_permission": false
}
```

### 3. Test Permission Assignment

#### Get Available Permissions for Assignment
```bash
GET /api/auth/available-permissions/
Authorization: Bearer <chairman_token>
```

**Response:**
```json
{
    "assignable_permissions": [
        {
            "codename": "manage_society",
            "name": "Manage Society",
            "description": "Manage society settings and data"
        },
        {
            "codename": "approve_members",
            "name": "Approve Members",
            "description": "Approve member registration requests"
        }
    ],
    "total_count": 8
}
```

#### Assign Permission to User
```bash
POST /api/auth/assign-permission/
Authorization: Bearer <chairman_token>
{
    "user_id": 5,
    "permission": "manage_billing",
    "granted": true
}
```

#### Revoke Permission from User
```bash
POST /api/auth/assign-permission/
Authorization: Bearer <chairman_token>
{
    "user_id": 5,
    "permission": "manage_notices",
    "granted": false
}
```

### 4. Test Access Control Based on Permissions

#### Test Billing Access (Requires 'manage_billing' permission)
```bash
# User WITHOUT manage_billing permission
GET /api/maintenance-bills/
Authorization: Bearer <member_token>
# Should return only their own bills

# User WITH manage_billing permission
GET /api/maintenance-bills/
Authorization: Bearer <chairman_with_billing_token>
# Should return all bills in their society
```

#### Test Notice Management (Requires 'manage_notices' permission)
```bash
# Try to create notice without permission
POST /api/notices/
Authorization: Bearer <member_token>
{
    "title": "Test Notice",
    "content": "This should fail",
    "society": 1
}
# Should return 403 Forbidden

# Create notice with permission
POST /api/notices/
Authorization: Bearer <chairman_token>
{
    "title": "Society Meeting",
    "content": "Monthly meeting scheduled",
    "society": 1
}
# Should succeed
```

### 5. Test Permission Management Interface

#### List User Permissions (ViewSet)
```bash
GET /api/user-permissions/?user=5
Authorization: Bearer <chairman_token>
```

#### Create User Permission
```bash
POST /api/user-permissions/
Authorization: Bearer <chairman_token>
{
    "user": 5,
    "permission": 2,
    "granted": true
}
```

#### View Specific User's Permissions
```bash
GET /api/auth/user-permissions/5/
Authorization: Bearer <chairman_token>
```

**Response:**
```json
{
    "user_id": 5,
    "user_name": "John Doe",
    "role": "MEMBER",
    "society": "Green Valley Society",
    "effective_permissions": ["manage_own_data", "book_amenities", "manage_billing"],
    "role_permissions": [
        {
            "codename": "manage_own_data",
            "name": "Manage Own Data",
            "description": "Manage personal profile and data"
        }
    ],
    "individual_permissions": [
        {
            "codename": "manage_billing",
            "name": "Manage Billing",
            "description": "Create and manage maintenance bills",
            "granted": true,
            "granted_by": "Society Chairman",
            "granted_at": "2024-01-15T10:30:00Z"
        }
    ]
}
```

### 6. Test Permission Boundaries

#### Test Unauthorized Permission Assignment
```bash
# Member trying to assign admin permission
POST /api/auth/assign-permission/
Authorization: Bearer <member_token>
{
    "user_id": 6,
    "permission": "manage_system",
    "granted": true
}
# Should return 403 Forbidden
```

#### Test Cross-Society Permission Assignment
```bash
# Chairman trying to assign permission to user in different society
POST /api/auth/assign-permission/
Authorization: Bearer <chairman_society1_token>
{
    "user_id": 7,  # User in Society 2
    "permission": "manage_society",
    "granted": true
}
# Should return 403 Forbidden
```

### 7. Test Data Access Based on Permissions

#### Society Data Access
```bash
# Admin can see all societies
GET /api/societies/
Authorization: Bearer <admin_token>

# Chairman can only see their society
GET /api/societies/
Authorization: Bearer <chairman_token>

# Member can only see their society
GET /api/societies/
Authorization: Bearer <member_token>
```

#### Billing Data Access
```bash
# User with manage_billing can see all bills in their society
GET /api/maintenance-bills/
Authorization: Bearer <chairman_with_billing_token>

# User with only view_own_bills can see only their bills
GET /api/maintenance-bills/
Authorization: Bearer <member_token>

# User without any billing permission gets empty result
GET /api/maintenance-bills/
Authorization: Bearer <staff_token>
```

## Permission Hierarchy Examples

### Admin Permissions
- Can assign any permission to any user
- Can access all data across all societies
- Can create sub-admins

### Sub-Admin Permissions
- Can assign most permissions (except admin-level)
- Can access multiple societies
- Can create society chairmen

### Society Chairman Permissions
- Can assign basic permissions within their society
- Can access only their society's data
- Can create staff and approve members

### Member Permissions
- Can only manage staff they created
- Can access only their own data
- Cannot assign permissions to others (unless granted)

## Error Responses

### Permission Denied
```json
{
    "error": "Permission denied. Required permission: manage_billing"
}
```

### Insufficient Rights for Assignment
```json
{
    "error": "You cannot assign these permissions: manage_system, create_admin"
}
```

### Cross-Society Access Denied
```json
{
    "error": "You do not have permission to manage this user"
}
```

## Best Practices for Testing

1. **Test Permission Inheritance**: Verify role-based permissions work correctly
2. **Test Permission Override**: Ensure individual permissions override role permissions
3. **Test Permission Revocation**: Verify revoked permissions are properly enforced
4. **Test Boundary Conditions**: Try unauthorized actions to ensure proper blocking
5. **Test Audit Trail**: Verify all permission changes are logged with proper attribution
6. **Test Performance**: Ensure permission checks don't significantly impact API performance

This permission system provides fine-grained control over user access while maintaining security and auditability.