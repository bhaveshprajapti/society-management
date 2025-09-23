from rest_framework import status, generics, permissions, viewsets
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django_filters.rest_framework import DjangoFilterBackend
from django.db import models
from django.shortcuts import get_object_or_404
from django.utils import timezone
from datetime import timedelta
from .models import *
from .serializers import *
from .utils import generate_bill_pdf
from .permissions import (
    has_permission, require_permission, PermissionBasedViewMixin,
    get_user_permissions, can_access_society_data, can_manage_user, HasModuleSubscription
)


# Authentication Views
@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def register(request):
    """User registration endpoint - creates registration request for approval"""
    serializer = UserRegistrationRequestSerializer(data=request.data)
    if serializer.is_valid():
        registration_request = serializer.save()
        return Response({
            'message': 'Registration request submitted successfully. Please wait for approval.',
            'request_id': registration_request.id,
            'status': registration_request.status
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# OTP Authentication Views
@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def request_otp(request):
    """Request OTP for phone number"""
    serializer = OTPRequestSerializer(data=request.data)
    if serializer.is_valid():
        phone_number = serializer.validated_data['phone_number']
        purpose = serializer.validated_data['purpose']
        user = serializer.validated_data.get('user')
        
        # Generate OTP
        otp = OTPVerification.generate_otp(phone_number, purpose, user)
        
        # In production, send OTP via SMS
        # For now, return OTP in response for testing
        return Response({
            'message': 'OTP sent successfully',
            'phone_number': phone_number,
            'otp_code': otp.otp_code,  # Remove this in production
            'expires_in_minutes': 5,
            'purpose': purpose
        }, status=status.HTTP_200_OK)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def verify_otp(request):
    """Verify OTP and login user"""
    serializer = OTPVerifySerializer(data=request.data)
    if serializer.is_valid():
        otp = serializer.validated_data['otp']
        user = serializer.validated_data.get('user')
        purpose = serializer.validated_data['purpose']
        
        try:
            # Verify the OTP
            otp.verify()
            
            if purpose == 'LOGIN' and user:
                # Generate JWT tokens for login
                refresh = RefreshToken.for_user(user)
                return Response({
                    'message': 'Login successful',
                    'user': UserProfileSerializer(user).data,
                    'tokens': {
                        'refresh': str(refresh),
                        'access': str(refresh.access_token),
                    }
                }, status=status.HTTP_200_OK)
            else:
                # For other purposes (registration, password reset)
                return Response({
                    'message': 'OTP verified successfully',
                    'phone_number': otp.phone_number,
                    'purpose': purpose,
                    'verified': True
                }, status=status.HTTP_200_OK)
                
        except ValueError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def login(request):
    """Traditional password-based login (fallback)"""
    serializer = UserLoginSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.validated_data['user']
        refresh = RefreshToken.for_user(user)
        return Response({
            'message': 'Login successful',
            'user': UserProfileSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        })
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def logout(request):
    """User logout endpoint"""
    try:
        refresh_token = request.data["refresh"]
        token = RefreshToken(refresh_token)
        token.blacklist()
        return Response({'message': 'Logout successful'})
    except Exception as e:
        return Response({'error': 'Invalid token'}, status=status.HTTP_400_BAD_REQUEST)


class UserProfileView(generics.RetrieveUpdateAPIView):
    """User profile view"""
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        return self.request.user


# Core ViewSets
class SocietyViewSet(PermissionBasedViewMixin, viewsets.ModelViewSet):
    """ViewSet for Society model"""
    queryset = Society.objects.all()
    serializer_class = SocietySerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['city', 'state']
    search_fields = ['name', 'city']
    
    def get_required_permission(self, method):
        if method in ['POST', 'PUT', 'PATCH', 'DELETE']:
            return 'manage_society'
        return None
    
    def filter_by_permissions(self, queryset, user):
        if user.role == 'ADMIN' or has_permission(user, 'manage_all_societies'):
            return queryset
        elif user.society:
            return queryset.filter(id=user.society.id)
        return queryset.none()


class FlatViewSet(PermissionBasedViewMixin, viewsets.ModelViewSet):
    """ViewSet for Flat model"""
    queryset = Flat.objects.all()
    serializer_class = FlatSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['society', 'block_number', 'type', 'listing_status']
    search_fields = ['flat_number', 'block_number']
    
    def get_required_permission(self, method):
        if method in ['POST', 'PUT', 'PATCH', 'DELETE']:
            return 'manage_society'
        return None
    
    def filter_by_permissions(self, queryset, user):
        if user.role == 'ADMIN' or has_permission(user, 'manage_all_societies'):
            return queryset
        elif user.society:
            return queryset.filter(society=user.society)
        return queryset.none()


class VehicleViewSet(viewsets.ModelViewSet):
    """ViewSet for Vehicle model"""
    queryset = Vehicle.objects.all()
    serializer_class = VehicleSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['owner', 'flat', 'type']
    search_fields = ['vehicle_number']

    def get_queryset(self):
        user = self.request.user
        if user.role == 'ADMIN':
            return Vehicle.objects.all()
        if user.role == 'SUB_ADMIN':
            if user.society:
                return Vehicle.objects.filter(flat__society=user.society)
            return Vehicle.objects.none()
        return Vehicle.objects.filter(owner=user)


# Billing ViewSets
class MaintenanceBillViewSet(PermissionBasedViewMixin, viewsets.ModelViewSet):
    """ViewSet for MaintenanceBill model"""
    queryset = MaintenanceBill.objects.all()
    serializer_class = MaintenanceBillSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['flat', 'status', 'payment_mode', 'bill_type']
    ordering = ['-created_at']
    
    def get_required_permission(self, method):
        if method in ['POST', 'PUT', 'PATCH', 'DELETE']:
            return 'manage_billing'
        elif method == 'GET':
            return 'view_own_bills'  # Will be overridden for broader access
        return None
    
    def filter_by_permissions(self, queryset, user):
        if has_permission(user, 'manage_billing'):
            # Can see all bills in their accessible societies
            if user.role == 'ADMIN' or has_permission(user, 'manage_all_societies'):
                return queryset
            elif user.society:
                return queryset.filter(flat__society=user.society)
        elif has_permission(user, 'view_own_bills'):
            # Can only see their own bills
            return queryset.filter(
                models.Q(flat__owner=user) | models.Q(flat__tenant=user)
            )
        return queryset.none()


    @action(detail=True, methods=['get'])
    def download_pdf(self, request, pk=None):
        """Generate and download a PDF for the bill"""
        bill = self.get_object()
        return generate_bill_pdf(bill)


class CommonExpenseViewSet(viewsets.ModelViewSet):
    """ViewSet for CommonExpense model"""
    queryset = CommonExpense.objects.all()
    serializer_class = CommonExpenseSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['society', 'created_by']
    search_fields = ['title']
    ordering = ['-created_at']

    def get_queryset(self):
        user = self.request.user
        if user.role == 'ADMIN':
            return CommonExpense.objects.all()
        if user.role == 'SUB_ADMIN':
            if user.society:
                return CommonExpense.objects.filter(society=user.society)
            return CommonExpense.objects.none()
        if user.society:
            return CommonExpense.objects.filter(society=user.society)
        return CommonExpense.objects.none()
    
    @action(detail=True, methods=['post'])
    def split_expense(self, request, pk=None):
        """Split the expense among all flats"""
        expense = self.get_object()
        expense.split_expense()
        return Response({'message': 'Expense split successfully'})


class CommonExpenseSplitViewSet(viewsets.ModelViewSet):
    """ViewSet for CommonExpenseSplit model"""
    queryset = CommonExpenseSplit.objects.all()
    serializer_class = CommonExpenseSplitSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['common_expense', 'flat', 'status']

    def get_queryset(self):
        user = self.request.user
        if user.role == 'ADMIN':
            return CommonExpenseSplit.objects.all()
        if user.role == 'SUB_ADMIN':
            if user.society:
                return CommonExpenseSplit.objects.filter(common_expense__society=user.society)
            return CommonExpenseSplit.objects.none()
        if user.society:
            return CommonExpenseSplit.objects.filter(flat__society=user.society)
        return CommonExpenseSplit.objects.none()


# Community ViewSets
class NoticeViewSet(PermissionBasedViewMixin, viewsets.ModelViewSet):
    """ViewSet for Notice model"""
    queryset = Notice.objects.all()
    serializer_class = NoticeSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['society', 'posted_by']
    search_fields = ['title', 'content']
    ordering = ['-created_at']
    
    def get_required_permission(self, method):
        if method in ['POST', 'PUT', 'PATCH', 'DELETE']:
            return 'manage_notices'
        return None
    
    def filter_by_permissions(self, queryset, user):
        if user.role == 'ADMIN' or has_permission(user, 'manage_all_societies'):
            return queryset
        elif user.society:
            return queryset.filter(
                models.Q(society=user.society) | models.Q(society__isnull=True)  # Include global notices
            )
        return queryset.filter(society__isnull=True)  # Only global notices


class AmenityViewSet(viewsets.ModelViewSet):
    """ViewSet for Amenity model"""
    queryset = Amenity.objects.all()
    serializer_class = AmenitySerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['society']
    search_fields = ['name']

    def get_queryset(self):
        user = self.request.user
        if user.role == 'ADMIN':
            return Amenity.objects.all()
        if user.role == 'SUB_ADMIN':
            if user.society:
                return Amenity.objects.filter(society=user.society)
            return Amenity.objects.none()
        if user.society:
            return Amenity.objects.filter(society=user.society)
        return Amenity.objects.none()


class AmenityBookingViewSet(viewsets.ModelViewSet):
    """ViewSet for AmenityBooking model"""
    queryset = AmenityBooking.objects.all()
    serializer_class = AmenityBookingSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['amenity', 'status', 'booked_by']
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'ADMIN':
            return AmenityBooking.objects.all()
        if user.role == 'SUB_ADMIN':
            if user.society:
                return AmenityBooking.objects.filter(amenity__society=user.society)
            return AmenityBooking.objects.none()
        return AmenityBooking.objects.filter(booked_by=user)


# Security ViewSets
class VisitorLogViewSet(PermissionBasedViewMixin, viewsets.ModelViewSet):
    """ViewSet for VisitorLog model"""
    queryset = VisitorLog.objects.all()
    serializer_class = VisitorLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['flat_to_visit', 'status']
    search_fields = ['name', 'phone_number']
    ordering = ['-created_at']

    def get_required_permission(self, method):
        if method in ['POST', 'PUT', 'PATCH', 'DELETE']:
            return 'manage_gate_logs'
        return None

    def filter_by_permissions(self, queryset, user):
        if user.role == 'ADMIN' or has_permission(user, 'manage_all_societies'):
            return queryset
        if user.society:
            if has_permission(user, 'manage_gate_logs'):
                return queryset.filter(flat_to_visit__society=user.society)
            # Members can see their own visitor logs
            return queryset.filter(flat_to_visit__owner=user) | queryset.filter(flat_to_visit__tenant=user)
        return queryset.none()


class ComplaintViewSet(PermissionBasedViewMixin, viewsets.ModelViewSet):
    """ViewSet for Complaint model"""
    queryset = Complaint.objects.all()
    serializer_class = ComplaintSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['flat', 'status', 'assigned_to']
    search_fields = ['title', 'description']
    ordering = ['-created_at']
    
    def get_required_permission(self, method):
        user = self.request.user
        if method == 'POST':
            return 'raise_complaints'
        elif method in ['PUT', 'PATCH', 'DELETE']:
            if user.role == 'STAFF':
                return 'manage_complaints_assigned'
            return 'manage_society'
        return None

    def filter_by_permissions(self, queryset, user):
        if has_permission(user, 'manage_society'):
            if user.role == 'ADMIN' or has_permission(user, 'manage_all_societies'):
                return queryset
            elif user.society:
                return queryset.filter(flat__society=user.society)
        elif has_permission(user, 'manage_complaints_assigned'):
            # Staff can see assigned complaints
            return queryset.filter(assigned_to=user)
        elif has_permission(user, 'raise_complaints'):
            # Members can see their own complaints
            return queryset.filter(raised_by=user)
        return queryset.none()


# Marketplace ViewSets
class MarketplaceListingViewSet(viewsets.ModelViewSet):
    """ViewSet for MarketplaceListing model"""
    queryset = MarketplaceListing.objects.all()
    serializer_class = MarketplaceListingSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'posted_by']
    search_fields = ['title', 'description']
    ordering = ['-created_at']
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'ADMIN':
            return MarketplaceListing.objects.all()
        if user.role == 'SUB_ADMIN':
            if user.society:
                return MarketplaceListing.objects.filter(posted_by__society=user.society)
            return MarketplaceListing.objects.none()
        # Members can see active listings and their own listings
        return MarketplaceListing.objects.filter(
            models.Q(status='ACTIVE') | models.Q(posted_by=user)
        )


class JobListingViewSet(viewsets.ModelViewSet):
    """ViewSet for JobListing model"""
    queryset = JobListing.objects.all()
    serializer_class = JobListingSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'posted_by']
    search_fields = ['title', 'description']
    ordering = ['-created_at']
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'ADMIN':
            return JobListing.objects.all()
        if user.role == 'SUB_ADMIN':
            if user.society:
                return JobListing.objects.filter(posted_by__society=user.society)
            return JobListing.objects.none()
        # Members can see active listings and their own listings
        return JobListing.objects.filter(
            models.Q(status='ACTIVE') | models.Q(posted_by=user)
        )


class AdBannerViewSet(viewsets.ModelViewSet):
    """ViewSet for AdBanner model"""
    queryset = AdBanner.objects.all()
    serializer_class = AdBannerSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['placement_location', 'is_active']

    def get_queryset(self):
        user = self.request.user
        if user.role == 'ADMIN':
            return AdBanner.objects.all()
        if user.role == 'SUB_ADMIN':
            # Assuming AdBanners are not society-specific, but if they were:
            # if user.society:
            #     return AdBanner.objects.filter(society=user.society)
            return AdBanner.objects.all() # Sub-admins can see all ads
        return AdBanner.objects.filter(is_active=True)


# Visit Pass ViewSet
class VisitPassViewSet(viewsets.ModelViewSet):
    """ViewSet for the VisitPass model"""
    queryset = VisitPass.objects.all()
    serializer_class = VisitPassSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['visiting_flat', 'status']
    search_fields = ['visitor_name', 'pass_id']
    ordering = ['-created_at']

    def get_queryset(self):
        user = self.request.user
        if user.role in ['ADMIN', 'SUB_ADMIN']:
            if user.society:
                return VisitPass.objects.filter(visiting_flat__society=user.society)
            return VisitPass.objects.all()
        return VisitPass.objects.filter(created_by=user)


# Pre-Approved Entry ViewSet
class PreApprovedEntryViewSet(viewsets.ModelViewSet):
    """ViewSet for the PreApprovedEntry model"""
    queryset = PreApprovedEntry.objects.all()
    serializer_class = PreApprovedEntrySerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['flat', 'entry_type', 'status']
    search_fields = ['cab_company', 'cab_number']
    ordering = ['-created_at']

    def get_queryset(self):
        user = self.request.user
        if user.role in ['ADMIN', 'SUB_ADMIN']:
            if user.society:
                return PreApprovedEntry.objects.filter(flat__society=user.society)
            return PreApprovedEntry.objects.all()
        return PreApprovedEntry.objects.filter(created_by=user)


# Nearest Shops ViewSet
class NearestShopViewSet(PermissionBasedViewMixin, viewsets.ModelViewSet):
    """ViewSet for NearestShop model"""
    queryset = NearestShop.objects.all()
    serializer_class = NearestShopSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['society', 'category']
    search_fields = ['name', 'address', 'description']
    ordering = ['-created_at']

    def get_required_permission(self, method):
        if method in ['POST', 'PUT', 'PATCH', 'DELETE']:
            return 'manage_society_data'  # Permission to add/edit shops
        return None

    def filter_by_permissions(self, queryset, user):
        # All users can view shops in their society
        if user.society:
            return queryset.filter(society=user.society)
        # Admins can see all shops
        if user.role == 'ADMIN':
            return queryset
        return queryset.none()


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def home_dashboard(request):
    """
    Aggregates data for the home screen dashboard.
    """
    user = request.user
    society = user.society
    
    if not society:
        return Response({"error": "User is not associated with a society."}, status=status.HTTP_400_BAD_REQUEST)

    # 1. Gate Updates (last 24 hours)
    one_day_ago = timezone.now() - timedelta(days=1)
    gate_updates = VisitorLog.objects.filter(
        flat_to_visit__society=society,
        created_at__gte=one_day_ago
    ).order_by('-created_at')[:5] # Limit to 5 recent updates

    # 2. Announcements
    announcements = Notice.objects.filter(
        models.Q(society=society) | models.Q(society__isnull=True)
    ).order_by('-created_at')[:2] # Limit to 2 recent announcements

    # 3. Shops Near You
    shops = NearestShop.objects.filter(society=society)[:5] # Limit to 5 shops

    # 4. Bills Summary (e.g., count of unpaid bills)
    unpaid_bills_count = MaintenanceBill.objects.filter(
        (models.Q(flat__owner=user) | models.Q(flat__tenant=user)),
        status__in=['PENDING', 'OVERDUE']
    ).count()

    data = {
        'gate_updates': VisitorLogSerializer(gate_updates, many=True).data,
        'announcements': NoticeSerializer(announcements, many=True).data,
        'shops_near_you': NearestShopSerializer(shops, many=True).data,
        'unpaid_bills_count': unpaid_bills_count,
    }

    return Response(data)


# Permission and User Management Views
@api_view(['POST'])
def create_user(request):
    """Create user by authorized roles"""
    user = request.user
    serializer = UserCreationSerializer(data=request.data, context={'request': request})
    
    if serializer.is_valid():
        target_role = serializer.validated_data['role']
        
        # Check if user has permission to create this role
        if not user.can_create_user(target_role):
            return Response({
                'error': f'You do not have permission to create {target_role} users'
            }, status=status.HTTP_403_FORBIDDEN)
        
        new_user = serializer.save(created_by=user, status='APPROVED', approved_by=user)
        return Response({
            'message': f'{target_role} created successfully',
            'user': UserProfileSerializer(new_user).data
        }, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserRegistrationRequestViewSet(viewsets.ModelViewSet):
    """ViewSet for managing user registration requests"""
    queryset = UserRegistrationRequest.objects.all()
    serializer_class = UserRegistrationRequestSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'requested_role', 'society']
    ordering = ['-requested_at']
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'ADMIN':
            return UserRegistrationRequest.objects.all()
        elif user.role == 'SUB_ADMIN':
            return UserRegistrationRequest.objects.filter(
                society=user.society,
                requested_role__in=['MEMBER', 'STAFF']
            )
        elif user.role == 'MEMBER':
            # Members can see staff requests they created
            return UserRegistrationRequest.objects.filter(
                employer=user,
                requested_role='STAFF'
            )
        return UserRegistrationRequest.objects.none()
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve a registration request"""
        registration_request = self.get_object()
        user = request.user
        
        # Check if user can approve this request
        if registration_request.status != 'PENDING':
            return Response({
                'error': 'Only pending requests can be approved'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check approval permissions
        can_approve = False
        if user.role == 'ADMIN':
            can_approve = True
        elif (user.role == 'SUB_ADMIN' and 
              registration_request.society == user.society and
              registration_request.requested_role in ['MEMBER', 'STAFF']):
            can_approve = True
        elif (user.role == 'MEMBER' and 
              registration_request.employer == user and
              registration_request.requested_role == 'STAFF'):
            can_approve = True
        
        if not can_approve:
            return Response({
                'error': 'You do not have permission to approve this request'
            }, status=status.HTTP_403_FORBIDDEN)
        
        try:
            created_user = registration_request.approve(user)
            return Response({
                'message': 'Registration request approved successfully',
                'user': UserProfileSerializer(created_user).data
            })
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject a registration request"""
        registration_request = self.get_object()
        user = request.user
        reason = request.data.get('reason', '')
        
        if registration_request.status != 'PENDING':
            return Response({
                'error': 'Only pending requests can be rejected'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Same permission check as approve
        can_reject = False
        if user.role == 'ADMIN':
            can_reject = True
        elif (user.role == 'SUB_ADMIN' and 
              registration_request.society == user.society and
              registration_request.requested_role in ['MEMBER', 'STAFF']):
            can_reject = True
        elif (user.role == 'MEMBER' and 
              registration_request.employer == user and
              registration_request.requested_role == 'STAFF'):
            can_reject = True
        
        if not can_reject:
            return Response({
                'error': 'You do not have permission to reject this request'
            }, status=status.HTTP_403_FORBIDDEN)
        
        try:
            registration_request.reject(user, reason)
            return Response({
                'message': 'Registration request rejected successfully'
            })
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class UserManagementViewSet(viewsets.ModelViewSet):
    """ViewSet for user management with role-based access"""
    queryset = User.objects.all()
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['role', 'status', 'society']
    search_fields = ['first_name', 'last_name', 'phone_number', 'email']
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'ADMIN':
            return User.objects.all()
        elif user.role == 'SUB_ADMIN':
            if user.society:
                return User.objects.filter(society=user.society)
            return User.objects.none()  # Or handle as an error
        elif user.role == 'MEMBER':
            # Members can see users in their society and staff they created
            return User.objects.filter(
                models.Q(society=user.society) | 
                models.Q(created_by=user, role='STAFF')
            )
        return User.objects.filter(id=user.id)  # Only self
    
    @action(detail=True, methods=['post'])
    def suspend(self, request, pk=None):
        """Suspend a user"""
        target_user = self.get_object()
        user = request.user
        
        # Check permissions
        if not user.can_approve_user(target_user):
            return Response({
                'error': 'You do not have permission to suspend this user'
            }, status=status.HTTP_403_FORBIDDEN)
        
        target_user.status = 'SUSPENDED'
        target_user.save()
        
        return Response({'message': 'User suspended successfully'})
    
    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        """Activate a suspended user"""
        target_user = self.get_object()
        user = request.user
        
        # Check permissions
        if not user.can_approve_user(target_user):
            return Response({
                'error': 'You do not have permission to activate this user'
            }, status=status.HTTP_403_FORBIDDEN)
        
        target_user.status = 'APPROVED'
        target_user.save()
        
        return Response({'message': 'User activated successfully'})


@api_view(['GET'])
def my_permissions(request):
    """Get current user's permissions"""
    user = request.user
    
    # Get all effective permissions
    effective_permissions = get_user_permissions(user)
    
    # Get role-based permissions
    role_permissions = RolePermission.objects.filter(role=user.role).select_related('permission')
    role_perm_list = [rp.permission.codename for rp in role_permissions]
    
    # Get individual permissions
    individual_permissions = UserPermission.objects.filter(
        user=user, granted=True
    ).select_related('permission')
    individual_perm_list = [up.permission.codename for up in individual_permissions]
    
    # Get revoked permissions
    revoked_permissions = UserPermission.objects.filter(
        user=user, granted=False
    ).select_related('permission')
    revoked_perm_list = [up.permission.codename for up in revoked_permissions]
    
    return Response({
        'user_id': user.id,
        'role': user.role,
        'society': user.society.name if user.society else None,
        'role_permissions': role_perm_list,
        'individual_permissions': individual_perm_list,
        'revoked_permissions': revoked_perm_list,
        'effective_permissions': effective_permissions,
        'can_create_roles': {
            'SUB_ADMIN': user.can_create_user('SUB_ADMIN'),
            'SOCIETY_CHAIRMAN': user.can_create_user('SOCIETY_CHAIRMAN'),
            'STAFF': user.can_create_user('STAFF'),
        },
        'can_assign_permissions': user.can_assign_permissions()
    })


@api_view(['POST'])
def check_permission(request):
    """Check if user has specific permission"""
    user = request.user
    permission_codename = request.data.get('permission')
    
    if not permission_codename:
        return Response({
            'error': 'Permission codename is required'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    has_perm = has_permission(user, permission_codename)
    
    return Response({
        'user_id': user.id,
        'permission': permission_codename,
        'has_permission': has_perm
    })


@api_view(['GET'])
def user_permissions(request, user_id):
    """Get permissions for a specific user (if authorized)"""
    requesting_user = request.user
    
    try:
        target_user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response({
            'error': 'User not found'
        }, status=status.HTTP_404_NOT_FOUND)
    
    # Check if requesting user can view target user's permissions
    if not can_manage_user(requesting_user, target_user) and requesting_user != target_user:
        return Response({
            'error': 'You do not have permission to view this user\'s permissions'
        }, status=status.HTTP_403_FORBIDDEN)
    
    # Get all effective permissions
    effective_permissions = get_user_permissions(target_user)
    
    # Get detailed permission breakdown
    role_permissions = RolePermission.objects.filter(role=target_user.role).select_related('permission')
    individual_permissions = UserPermission.objects.filter(user=target_user).select_related('permission')
    
    role_perms_detail = []
    for rp in role_permissions:
        role_perms_detail.append({
            'codename': rp.permission.codename,
            'name': rp.permission.name,
            'description': rp.permission.description
        })
    
    individual_perms_detail = []
    for up in individual_permissions:
        individual_perms_detail.append({
            'codename': up.permission.codename,
            'name': up.permission.name,
            'description': up.permission.description,
            'granted': up.granted,
            'granted_by': up.granted_by.get_full_name(),
            'granted_at': up.granted_at
        })
    
    return Response({
        'user_id': target_user.id,
        'user_name': target_user.get_full_name(),
        'role': target_user.role,
        'society': target_user.society.name if target_user.society else None,
        'effective_permissions': effective_permissions,
        'role_permissions': role_perms_detail,
        'individual_permissions': individual_perms_detail
    })


@api_view(['GET'])
def available_permissions(request):
    """Get permissions that current user can assign to others"""
    user = request.user
    
    if not user.can_assign_permissions():
        return Response({
            'error': 'You do not have permission to assign permissions'
        }, status=status.HTTP_403_FORBIDDEN)
    
    assignable_permissions = user.get_assignable_permissions()
    permissions_data = []
    
    for permission in assignable_permissions:
        permissions_data.append({
            'codename': permission.codename,
            'name': permission.name,
            'description': permission.description
        })
    
    return Response({
        'assignable_permissions': permissions_data,
        'total_count': len(permissions_data)
    })


@api_view(['POST'])
def assign_permission(request):
    """Assign or revoke permission for a user"""
    user = request.user
    target_user_id = request.data.get('user_id')
    permission_codename = request.data.get('permission')
    granted = request.data.get('granted', True)
    
    if not user.can_assign_permissions():
        return Response({
            'error': 'You do not have permission to assign permissions'
        }, status=status.HTTP_403_FORBIDDEN)
    
    try:
        target_user = User.objects.get(id=target_user_id)
        permission = Permission.objects.get(codename=permission_codename)
    except (User.DoesNotExist, Permission.DoesNotExist):
        return Response({
            'error': 'User or permission not found'
        }, status=status.HTTP_404_NOT_FOUND)
    
    # Check if user can assign this permission
    assignable_permissions = user.get_assignable_permissions()
    if permission not in assignable_permissions:
        return Response({
            'error': f'You cannot assign the permission: {permission_codename}'
        }, status=status.HTTP_403_FORBIDDEN)
    
    # Check if user can manage the target user
    if not user.can_approve_user(target_user):
        return Response({
            'error': 'You do not have permission to manage this user'
        }, status=status.HTTP_403_FORBIDDEN)
    
    # Create or update permission
    user_permission, created = UserPermission.objects.update_or_create(
        user=target_user,
        permission=permission,
        defaults={
            'granted': granted,
            'granted_by': user
        }
    )
    
    action = "granted" if granted else "revoked"
    return Response({
        'message': f'Permission {permission_codename} {action} successfully for {target_user.get_full_name()}'
    })


class PermissionViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing permissions"""
    queryset = Permission.objects.all()
    serializer_class = PermissionSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    search_fields = ['name', 'codename', 'description']
    
    def get_queryset(self):
        user = self.request.user
        if user.can_assign_permissions():
            return user.get_assignable_permissions()
        return Permission.objects.none()


class UserPermissionViewSet(viewsets.ModelViewSet):
    """ViewSet for managing user permissions"""
    queryset = UserPermission.objects.all()
    serializer_class = UserPermissionSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['user', 'permission', 'granted']

    def get_queryset(self):
        user = self.request.user
        if user.role == 'ADMIN':
            return UserPermission.objects.all()
        elif user.role == 'SUB_ADMIN':
            if user.society:
                return UserPermission.objects.filter(user__society=user.society)
            return UserPermission.objects.none()
        elif user.role == 'SOCIETY_CHAIRMAN':
            return UserPermission.objects.filter(user__society=user.society)
        return UserPermission.objects.filter(user=user)

    def perform_create(self, serializer):
        user = self.request.user
        target_user = serializer.validated_data['user']
        permission = serializer.validated_data['permission']

        if not user.can_assign_permissions():
            raise serializers.ValidationError("You don't have permission to assign permissions")

        if not user.can_approve_user(target_user):
            raise serializers.ValidationError("You cannot manage this user")

        assignable_permissions = user.get_assignable_permissions()
        if permission not in assignable_permissions:
            raise serializers.ValidationError(f"You cannot assign this permission: {permission.name}")

        serializer.save(granted_by=user)


# Enhanced Staff Management ViewSets
class StaffProfileViewSet(PermissionBasedViewMixin, viewsets.ModelViewSet):
    """ViewSet for StaffProfile model"""
    queryset = StaffProfile.objects.all()
    serializer_class = StaffProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['department', 'designation', 'is_active']
    search_fields = ['user__first_name', 'user__last_name', 'employee_id']

    def get_required_permission(self, method):
        if method in ['POST', 'PUT', 'PATCH', 'DELETE']:
            return 'manage_staff'
        return None

    def filter_by_permissions(self, queryset, user):
        if user.role == 'ADMIN' or has_permission(user, 'manage_all_societies'):
            return queryset
        elif user.role == 'SUB_ADMIN' and user.society:
            return queryset.filter(user__society=user.society)
        elif has_permission(user, 'manage_staff') and user.society:
            return queryset.filter(user__society=user.society)
        return queryset.none()


class StaffDocumentViewSet(PermissionBasedViewMixin, viewsets.ModelViewSet):
    """ViewSet for StaffDocument model"""
    queryset = StaffDocument.objects.all()
    serializer_class = StaffDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['staff_profile', 'document_type']


# Enhanced Society and Flat Management ViewSets
class SocietyPhotoViewSet(PermissionBasedViewMixin, viewsets.ModelViewSet):
    """ViewSet for SocietyPhoto model"""
    queryset = SocietyPhoto.objects.all()
    serializer_class = SocietyPhotoSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['society', 'category']

    def get_required_permission(self, method):
        if method in ['POST', 'PUT', 'PATCH', 'DELETE']:
            return 'manage_society_data'
        return None

    def filter_by_permissions(self, queryset, user):
        if user.role == 'ADMIN' or has_permission(user, 'manage_all_societies'):
            return queryset
        elif user.society:
            return queryset.filter(society=user.society)
        return queryset.none()


class SocietyDocumentViewSet(PermissionBasedViewMixin, viewsets.ModelViewSet):
    """ViewSet for SocietyDocument model"""
    queryset = SocietyDocument.objects.all()
    serializer_class = SocietyDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['society', 'document_type']

    def get_required_permission(self, method):
        if method in ['POST', 'PUT', 'PATCH', 'DELETE']:
            return 'manage_society_data'
        return None

    def filter_by_permissions(self, queryset, user):
        if user.role == 'ADMIN' or has_permission(user, 'manage_all_societies'):
            return queryset
        elif user.society:
            return queryset.filter(society=user.society)
        return queryset.none()


class SocietyFacilityViewSet(PermissionBasedViewMixin, viewsets.ModelViewSet):
    """ViewSet for SocietyFacility model"""
    queryset = SocietyFacility.objects.all()
    serializer_class = SocietyFacilitySerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['society', 'is_available']

    def get_required_permission(self, method):
        if method in ['POST', 'PUT', 'PATCH', 'DELETE']:
            return 'manage_society_data'
        return None

    def filter_by_permissions(self, queryset, user):
        if user.role == 'ADMIN' or has_permission(user, 'manage_all_societies'):
            return queryset
        elif user.society:
            return queryset.filter(society=user.society)
        return queryset.none()


class FlatPhotoViewSet(PermissionBasedViewMixin, viewsets.ModelViewSet):
    """ViewSet for FlatPhoto model"""
    queryset = FlatPhoto.objects.all()
    serializer_class = FlatPhotoSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['flat']

    def get_required_permission(self, method):
        if method in ['POST', 'PUT', 'PATCH', 'DELETE']:
            return 'manage_society_data'  # Or a more specific permission
        return None

    def filter_by_permissions(self, queryset, user):
        if user.role == 'ADMIN' or has_permission(user, 'manage_all_societies'):
            return queryset
        elif user.role == 'SUB_ADMIN' and user.society:
            return queryset.filter(staff_profile__user__society=user.society)
        elif has_permission(user, 'manage_staff') and user.society:
            return queryset.filter(staff_profile__user__society=user.society)
        return queryset.none()
    
    def perform_create(self, serializer):
        # Validate permission assignment
        user = self.request.user
        target_user = serializer.validated_data['user']
        permission = serializer.validated_data['permission']
        
        if not user.can_assign_permissions():
            raise serializers.ValidationError("You don't have permission to assign permissions")
        
        if not user.can_approve_user(target_user):
            raise serializers.ValidationError("You cannot manage this user")
        
        assignable_permissions = user.get_assignable_permissions()
        if permission not in assignable_permissions:
            raise serializers.ValidationError(f"You cannot assign this permission: {permission.name}")
        
        serializer.save(granted_by=user)
