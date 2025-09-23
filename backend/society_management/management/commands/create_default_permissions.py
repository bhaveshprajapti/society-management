from django.core.management.base import BaseCommand
from society_management.models import Permission, RolePermission


class Command(BaseCommand):
    help = 'Create default permissions for the system'

    def handle(self, *args, **options):
        # Define default permissions
        permissions_data = [
            # System Level Permissions
            ('System Management', 'manage_system', 'Full system administration access'),
            ('Create Admin Users', 'create_admin', 'Create admin and sub-admin users'),
            ('Manage All Societies', 'manage_all_societies', 'Access and manage all societies'),
            ('View System Reports', 'view_system_reports', 'Access system-wide reports and analytics'),
            
            # Society Level Permissions
            ('Manage Society', 'manage_society', 'Manage society settings and data'),
            ('Approve Members', 'approve_members', 'Approve member registration requests'),
            ('Manage Staff', 'manage_staff', 'Create and manage staff members'),
            ('Manage Amenities', 'manage_amenities', 'Create and manage society amenities'),
            ('Manage Notices', 'manage_notices', 'Create and manage society notices'),
            ('View Society Reports', 'view_society_reports', 'Access society reports and analytics'),
            
            # Financial Permissions
            ('Manage Billing', 'manage_billing', 'Create and manage maintenance bills'),
            ('Manage Expenses', 'manage_expenses', 'Create and manage common expenses'),
            ('View Financial Reports', 'view_financial_reports', 'Access financial reports'),
            ('Process Payments', 'process_payments', 'Process and verify payments'),
            
            # Member Permissions
            ('Manage Own Data', 'manage_own_data', 'Manage personal profile and data'),
            ('Book Amenities', 'book_amenities', 'Book society amenities'),
            ('Raise Complaints', 'raise_complaints', 'Raise complaints and service requests'),
            ('View Own Bills', 'view_own_bills', 'View personal bills and payments'),
            ('Manage Visitors', 'manage_visitors', 'Add and manage visitor entries'),
            
            # Staff Permissions
            ('View Assigned Tasks', 'view_assigned_tasks', 'View tasks assigned to staff'),
            ('Update Task Status', 'update_task_status', 'Update status of assigned tasks'),
            ('Access Visitor Logs', 'access_visitor_logs', 'Access and manage visitor logs'),
            
            # Marketplace Permissions
            ('Post Listings', 'post_listings', 'Post marketplace and job listings'),
            ('Approve Listings', 'approve_listings', 'Approve marketplace and job listings'),
            ('Manage Advertisements', 'manage_advertisements', 'Manage advertisement banners'),
        ]

        # Create permissions
        created_count = 0
        for name, codename, description in permissions_data:
            permission, created = Permission.objects.get_or_create(
                codename=codename,
                defaults={
                    'name': name,
                    'description': description
                }
            )
            if created:
                created_count += 1
                self.stdout.write(f"Created permission: {name}")

        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {created_count} permissions')
        )

        # Create default role permissions
        role_permissions = {
            'ADMIN': [
                'manage_system', 'create_admin', 'manage_all_societies', 'view_system_reports',
                'manage_society', 'approve_members', 'manage_staff', 'manage_amenities',
                'manage_notices', 'view_society_reports', 'manage_billing', 'manage_expenses',
                'view_financial_reports', 'process_payments', 'approve_listings', 'manage_advertisements'
            ],
            'SUB_ADMIN': [
                'manage_all_societies', 'manage_society', 'approve_members', 'manage_staff',
                'manage_amenities', 'manage_notices', 'view_society_reports', 'manage_billing',
                'manage_expenses', 'view_financial_reports', 'approve_listings'
            ],
            'SOCIETY_CHAIRMAN': [
                'manage_society', 'approve_members', 'manage_staff', 'manage_amenities',
                'manage_notices', 'view_society_reports', 'manage_billing', 'manage_expenses',
                'view_financial_reports', 'approve_listings'
            ],
            'MEMBER': [
                'manage_own_data', 'book_amenities', 'raise_complaints', 'view_own_bills',
                'manage_visitors', 'post_listings', 'manage_staff'
            ],
            'STAFF': [
                'view_assigned_tasks', 'update_task_status', 'access_visitor_logs'
            ]
        }

        # Create role permissions
        role_perm_count = 0
        for role, permission_codes in role_permissions.items():
            for code in permission_codes:
                try:
                    permission = Permission.objects.get(codename=code)
                    role_perm, created = RolePermission.objects.get_or_create(
                        role=role,
                        permission=permission
                    )
                    if created:
                        role_perm_count += 1
                except Permission.DoesNotExist:
                    self.stdout.write(f"Permission {code} not found for role {role}")

        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {role_perm_count} role permissions')
        )