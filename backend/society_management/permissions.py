from functools import wraps
from rest_framework.response import Response
from rest_framework import status, permissions
from django.db import models
from django.utils import timezone
from .models import Permission, RolePermission, UserPermission, SocietySubscription


def has_permission(user, permission_codename):
    """Check if user has a specific permission"""
    if not user.is_authenticated:
        return False
    
    # Get role-based permissions
    role_permissions = RolePermission.objects.filter(
        role=user.role,
        permission__codename=permission_codename
    ).exists()
    
    # Get individual permissions
    user_permission = UserPermission.objects.filter(
        user=user,
        permission__codename=permission_codename
    ).first()
    
    # If user has individual permission setting, use that
    if user_permission:
        return user_permission.granted
    
    # Otherwise, use role-based permission
    return role_permissions


def require_permission(permission_codename):
    """Decorator to require specific permission for view access"""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not has_permission(request.user, permission_codename):
                return Response({
                    'error': f'Permission denied. Required permission: {permission_codename}'
                }, status=status.HTTP_403_FORBIDDEN)
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


class PermissionBasedViewMixin:
    """Mixin to add permission-based filtering to ViewSets"""
    
    def get_queryset(self):
        """Override to filter queryset based on user permissions"""
        user = self.request.user
        queryset = super().get_queryset()
        
        # Apply permission-based filtering
        return self.filter_by_permissions(queryset, user)
    
    def filter_by_permissions(self, queryset, user):
        """Filter queryset based on user permissions - override in subclasses"""
        return queryset
    
    def check_object_permissions(self, request, obj):
        """Check permissions for specific object access"""
        super().check_object_permissions(request, obj)
        
        # Add custom permission checks here
        if hasattr(self, 'get_required_permission'):
            required_permission = self.get_required_permission(request.method)
            if required_permission and not has_permission(request.user, required_permission):
                self.permission_denied(
                    request,
                    message=f'Permission denied. Required: {required_permission}'
                )


def get_user_permissions(user):
    """Get all effective permissions for a user"""
    if not user.is_authenticated:
        return []
    
    # Get role-based permissions
    role_permissions = RolePermission.objects.filter(role=user.role).select_related('permission')
    role_perm_codes = set(rp.permission.codename for rp in role_permissions)
    
    # Get individual permissions (granted and revoked)
    individual_permissions = UserPermission.objects.filter(user=user).select_related('permission')
    
    granted_perms = set()
    revoked_perms = set()
    
    for up in individual_permissions:
        if up.granted:
            granted_perms.add(up.permission.codename)
        else:
            revoked_perms.add(up.permission.codename)
    
    # Calculate effective permissions: (role + granted) - revoked
    effective_permissions = (role_perm_codes | granted_perms) - revoked_perms
    
    return list(effective_permissions)


def can_access_society_data(user, society):
    """Check if user can access data for a specific society"""
    if user.role == 'ADMIN':
        return True
    elif user.role in ['SUB_ADMIN', 'MEMBER', 'STAFF']:
        return user.society == society
    return False


def can_manage_user(manager, target_user):
    """Check if manager can manage target user"""
    if manager.role == 'ADMIN':
        return True
    elif manager.role == 'SUB_ADMIN':
        return (target_user.role in ['MEMBER', 'STAFF'] and 
                target_user.society == manager.society)
    elif manager.role == 'MEMBER':
        # Members can manage staff they created
        return (target_user.role == 'STAFF' and 
                target_user.created_by == manager)
    return False


class HasModuleSubscription(permissions.BasePermission):
    """Permission to check if the user's society has an active subscription to a module"""
    def __init__(self, module_codename):
        self.module_codename = module_codename

    def has_permission(self, request, view):
        user = request.user

        if not user.is_authenticated:
            return False

        # Super admins have access to all modules
        if user.role == 'ADMIN':
            return True

        if not user.society:
            return False

        # For now, allow all authenticated users (subscription check can be added later)
        return True

        # Check for an active subscription (commented out for now)
        # return SocietySubscription.objects.filter(
        #     society=user.society,
        #     module__codename=self.module_codename,
        #     is_active=True,
        #     start_date__lte=timezone.now().date(),
        #     end_date__gte=timezone.now().date()
        # ).exists()


def create_module_permission(module_codename):
    """Factory function to create HasModuleSubscription instances"""
    class ModulePermission(HasModuleSubscription):
        def __init__(self):
            super().__init__(module_codename)
    return ModulePermission