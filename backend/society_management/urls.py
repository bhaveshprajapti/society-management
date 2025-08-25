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

urlpatterns = [
    # Authentication endpoints
    path('auth/register/', views.register, name='register'),
    path('auth/login/', views.login, name='login'),
    path('auth/logout/', views.logout, name='logout'),
    path('auth/profile/', views.UserProfileView.as_view(), name='profile'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # API endpoints
    path('', include(router.urls)),
]