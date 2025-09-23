from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

# Create router and register viewsets
router = DefaultRouter()
router.register(r'societies', views.SocietyViewSet)
router.register(r'flats', views.FlatViewSet)
router.register(r'vehicles', views.VehicleViewSet)
router.register(r'maintenance-bills', views.MaintenanceBillViewSet)
router.register(r'common-expenses', views.CommonExpenseViewSet)
router.register(r'expense-splits', views.CommonExpenseSplitViewSet)
router.register(r'notices', views.NoticeViewSet)
router.register(r'amenities', views.AmenityViewSet)
router.register(r'amenity-bookings', views.AmenityBookingViewSet)
router.register(r'visitors', views.VisitorLogViewSet)
router.register(r'complaints', views.ComplaintViewSet)
router.register(r'marketplace', views.MarketplaceListingViewSet)
router.register(r'jobs', views.JobListingViewSet)
router.register(r'ad-banners', views.AdBannerViewSet)
router.register(r'nearest-shops', views.NearestShopViewSet)
router.register(r'visit-passes', views.VisitPassViewSet)
router.register(r'pre-approved-entries', views.PreApprovedEntryViewSet)

# Permission and User Management
router.register(r'registration-requests', views.UserRegistrationRequestViewSet)
router.register(r'users', views.UserManagementViewSet)
router.register(r'permissions', views.PermissionViewSet)
router.register(r'user-permissions', views.UserPermissionViewSet)

router.register(r'staff-profiles', views.StaffProfileViewSet)
router.register(r'staff-documents', views.StaffDocumentViewSet)

router.register(r'society-photos', views.SocietyPhotoViewSet)
router.register(r'society-documents', views.SocietyDocumentViewSet)
router.register(r'society-facilities', views.SocietyFacilityViewSet)
router.register(r'flat-photos', views.FlatPhotoViewSet)
    # router.register(r'parking-slots', views.ParkingSlotViewSet)  # Removed: not implemented

    # router.register(r'amenity-photos', views.AmenityPhotoViewSet)  # Removed: not implemented
    # router.register(r'amenity-availability', views.AmenityAvailabilityViewSet)  # Removed: not implemented

    # router.register(r'society-accounts', views.SocietyAccountViewSet)  # Removed: not implemented
    # router.register(r'society-income', views.SocietyIncomeViewSet)  # Removed: not implemented
    # router.register(r'society-expenses', views.SocietyExpenseViewSet)  # Removed: not implemented

    # router.register(r'vendors', views.VendorViewSet)  # Removed: not implemented
    # router.register(r'service-requests', views.ServiceRequestViewSet)  # Removed: not implemented

    # router.register(r'society-events', views.SocietyEventViewSet)  # Removed: not implemented
    # router.register(r'meetings', views.MeetingViewSet)  # Removed: not implemented

urlpatterns = [
    # Authentication endpoints
    path('auth/register/', views.register, name='register'),
    path('auth/login/', views.login, name='login'),  # Traditional password login
    path('auth/logout/', views.logout, name='logout'),
    path('auth/profile/', views.UserProfileView.as_view(), name='profile'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # OTP Authentication endpoints
    path('auth/request-otp/', views.request_otp, name='request_otp'),
    path('auth/verify-otp/', views.verify_otp, name='verify_otp'),
    
    # User Management endpoints
    path('auth/create-user/', views.create_user, name='create_user'),
    path('auth/my-permissions/', views.my_permissions, name='my_permissions'),
    path('auth/check-permission/', views.check_permission, name='check_permission'),
    path('auth/user-permissions/<int:user_id>/', views.user_permissions, name='user_permissions'),
    path('auth/available-permissions/', views.available_permissions, name='available_permissions'),
    path('auth/assign-permission/', views.assign_permission, name='assign_permission'),
    
    # path('chairman/dashboard/', views.chairman_dashboard, name='chairman_dashboard'),  # Removed: not implemented
    
    path('home-dashboard/', views.home_dashboard, name='home_dashboard'),

    # API endpoints
    path('', include(router.urls)),
]