from rest_framework import status, generics, permissions, viewsets
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django_filters.rest_framework import DjangoFilterBackend
from django.db import models
from .models import *
from .serializers import *


# Authentication Views
@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def register(request):
    """User registration endpoint"""
    serializer = UserRegistrationSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response({
            'message': 'User registered successfully',
            'user': UserProfileSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def login(request):
    """User login endpoint"""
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
class SocietyViewSet(viewsets.ModelViewSet):
    """ViewSet for Society model"""
    queryset = Society.objects.all()
    serializer_class = SocietySerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['city', 'state']
    search_fields = ['name', 'city']


class FlatViewSet(viewsets.ModelViewSet):
    """ViewSet for Flat model"""
    queryset = Flat.objects.all()
    serializer_class = FlatSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['society', 'block_number', 'type']
    search_fields = ['flat_number', 'block_number']


class VehicleViewSet(viewsets.ModelViewSet):
    """ViewSet for Vehicle model"""
    queryset = Vehicle.objects.all()
    serializer_class = VehicleSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['owner', 'flat', 'type']
    search_fields = ['vehicle_number']


# Billing ViewSets
class MaintenanceBillViewSet(viewsets.ModelViewSet):
    """ViewSet for MaintenanceBill model"""
    queryset = MaintenanceBill.objects.all()
    serializer_class = MaintenanceBillSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['flat', 'status', 'payment_mode']
    ordering = ['-created_at']
    
    def get_queryset(self):
        user = self.request.user
        if user.role in ['ADMIN', 'SUB_ADMIN']:
            return MaintenanceBill.objects.all()
        # Members can only see their own bills
        return MaintenanceBill.objects.filter(
            models.Q(flat__owner=user) | models.Q(flat__tenant=user)
        )


class CommonExpenseViewSet(viewsets.ModelViewSet):
    """ViewSet for CommonExpense model"""
    queryset = CommonExpense.objects.all()
    serializer_class = CommonExpenseSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['society', 'created_by']
    search_fields = ['title']
    ordering = ['-created_at']
    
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


# Community ViewSets
class NoticeViewSet(viewsets.ModelViewSet):
    """ViewSet for Notice model"""
    queryset = Notice.objects.all()
    serializer_class = NoticeSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['society', 'posted_by']
    search_fields = ['title', 'content']
    ordering = ['-created_at']


class AmenityViewSet(viewsets.ModelViewSet):
    """ViewSet for Amenity model"""
    queryset = Amenity.objects.all()
    serializer_class = AmenitySerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['society']
    search_fields = ['name']


class AmenityBookingViewSet(viewsets.ModelViewSet):
    """ViewSet for AmenityBooking model"""
    queryset = AmenityBooking.objects.all()
    serializer_class = AmenityBookingSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['amenity', 'status', 'booked_by']
    
    def get_queryset(self):
        user = self.request.user
        if user.role in ['ADMIN', 'SUB_ADMIN']:
            return AmenityBooking.objects.all()
        return AmenityBooking.objects.filter(booked_by=user)


# Security ViewSets
class VisitorLogViewSet(viewsets.ModelViewSet):
    """ViewSet for VisitorLog model"""
    queryset = VisitorLog.objects.all()
    serializer_class = VisitorLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['flat_to_visit', 'status']
    search_fields = ['name', 'phone_number']
    ordering = ['-created_at']


class ComplaintViewSet(viewsets.ModelViewSet):
    """ViewSet for Complaint model"""
    queryset = Complaint.objects.all()
    serializer_class = ComplaintSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['flat', 'status', 'assigned_to']
    search_fields = ['title', 'description']
    ordering = ['-created_at']
    
    def get_queryset(self):
        user = self.request.user
        if user.role in ['ADMIN', 'SUB_ADMIN']:
            return Complaint.objects.all()
        elif user.role == 'STAFF':
            return Complaint.objects.filter(assigned_to=user)
        return Complaint.objects.filter(raised_by=user)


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
        if user.role in ['ADMIN', 'SUB_ADMIN']:
            return MarketplaceListing.objects.all()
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
        if user.role in ['ADMIN', 'SUB_ADMIN']:
            return JobListing.objects.all()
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
