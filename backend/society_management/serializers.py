from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from .models import *


# Authentication Serializers
class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration"""
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = ('phone_number', 'email', 'first_name', 'last_name', 
                 'password', 'password_confirm', 'role')
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError("Passwords don't match")
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        user = User.objects.create_user(**validated_data)
        return user


class UserLoginSerializer(serializers.Serializer):
    """Serializer for user login"""
    phone_number = serializers.CharField()
    password = serializers.CharField()
    
    def validate(self, attrs):
        phone_number = attrs.get('phone_number')
        password = attrs.get('password')
        
        if phone_number and password:
            user = authenticate(username=phone_number, password=password)
            if not user:
                raise serializers.ValidationError('Invalid credentials')
            if not user.is_active:
                raise serializers.ValidationError('User account is disabled')
            if user.status != 'APPROVED':
                raise serializers.ValidationError('User account is not approved yet')
            attrs['user'] = user
        else:
            raise serializers.ValidationError('Must include phone number and password')
        
        return attrs


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for user profile"""
    society_name = serializers.CharField(source='society.name', read_only=True)
    
    class Meta:
        model = User
        fields = ('id', 'phone_number', 'email', 'first_name', 'last_name', 'whatsapp_number',
                 'profile_picture', 'role', 'society', 'society_name', 
                 'is_active', 'date_joined')
        read_only_fields = ('id', 'date_joined', 'role')


# Core Models Serializers
class SocietySerializer(serializers.ModelSerializer):
    """Serializer for Society model"""
    flats_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Society
        fields = '__all__'
    
    def get_flats_count(self, obj):
        return obj.flats.count()



class FlatPhotoSerializer(serializers.ModelSerializer):
    """Serializer for FlatPhoto model"""
    class Meta:
        model = FlatPhoto
        fields = ('id', 'photo_url')

class FlatSerializer(serializers.ModelSerializer):
    """Serializer for Flat model"""
    society_name = serializers.CharField(source='society.name', read_only=True)
    owner_name = serializers.CharField(source='owner.get_full_name', read_only=True)
    tenant_name = serializers.CharField(source='tenant.get_full_name', read_only=True)
    listed_by_name = serializers.CharField(source='listed_by.get_full_name', read_only=True)
    photos = FlatPhotoSerializer(many=True, read_only=True)

    class Meta:
        model = Flat
        fields = '__all__'


class VehicleSerializer(serializers.ModelSerializer):
    """Serializer for Vehicle model"""
    owner_name = serializers.CharField(source='owner.get_full_name', read_only=True)
    flat_number = serializers.CharField(source='flat.flat_number', read_only=True)
    
    class Meta:
        model = Vehicle
        fields = '__all__'


# Billing Serializers
class MaintenanceBillSerializer(serializers.ModelSerializer):
    """Serializer for MaintenanceBill model"""
    flat_details = serializers.CharField(source='flat.__str__', read_only=True)
    
    class Meta:
        model = MaintenanceBill
        fields = '__all__'


class CommonExpenseSerializer(serializers.ModelSerializer):
    """Serializer for CommonExpense model"""
    society_name = serializers.CharField(source='society.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    splits_count = serializers.SerializerMethodField()
    
    class Meta:
        model = CommonExpense
        fields = '__all__'
        read_only_fields = ('created_by',)
    
    def get_splits_count(self, obj):
        return obj.splits.count()
    
    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class CommonExpenseSplitSerializer(serializers.ModelSerializer):
    """Serializer for CommonExpenseSplit model"""
    expense_title = serializers.CharField(source='common_expense.title', read_only=True)
    flat_details = serializers.CharField(source='flat.__str__', read_only=True)
    
    class Meta:
        model = CommonExpenseSplit
        fields = '__all__'


# Community Serializers
class NoticeSerializer(serializers.ModelSerializer):
    """Serializer for Notice model"""
    posted_by_name = serializers.CharField(source='posted_by.get_full_name', read_only=True)
    society_name = serializers.CharField(source='society.name', read_only=True)
    
    class Meta:
        model = Notice
        fields = '__all__'
        read_only_fields = ('posted_by',)
    
    def create(self, validated_data):
        validated_data['posted_by'] = self.context['request'].user
        return super().create(validated_data)


class AmenitySerializer(serializers.ModelSerializer):
    """Serializer for Amenity model"""
    society_name = serializers.CharField(source='society.name', read_only=True)
    
    class Meta:
        model = Amenity
        fields = '__all__'


class AmenityBookingSerializer(serializers.ModelSerializer):
    """Serializer for AmenityBooking model"""
    amenity_name = serializers.CharField(source='amenity.name', read_only=True)
    booked_by_name = serializers.CharField(source='booked_by.get_full_name', read_only=True)
    
    class Meta:
        model = AmenityBooking
        fields = '__all__'
        read_only_fields = ('booked_by',)
    
    def create(self, validated_data):
        validated_data['booked_by'] = self.context['request'].user
        return super().create(validated_data)


# Security Serializers
class VisitorLogSerializer(serializers.ModelSerializer):
    """Serializer for VisitorLog model"""
    flat_details = serializers.CharField(source='flat_to_visit.__str__', read_only=True)
    
    class Meta:
        model = VisitorLog
        fields = '__all__'


class ComplaintSerializer(serializers.ModelSerializer):
    """Serializer for Complaint model"""
    raised_by_name = serializers.CharField(source='raised_by.get_full_name', read_only=True)
    assigned_to_name = serializers.CharField(source='assigned_to.get_full_name', read_only=True)
    flat_details = serializers.CharField(source='flat.__str__', read_only=True)
    
    class Meta:
        model = Complaint
        fields = '__all__'
        read_only_fields = ('raised_by',)
    
    def create(self, validated_data):
        validated_data['raised_by'] = self.context['request'].user
        return super().create(validated_data)


# Marketplace Serializers
class MarketplaceListingSerializer(serializers.ModelSerializer):
    """Serializer for MarketplaceListing model"""
    posted_by_name = serializers.CharField(source='posted_by.get_full_name', read_only=True)
    
    class Meta:
        model = MarketplaceListing
        fields = '__all__'
        read_only_fields = ('posted_by',)
    
    def create(self, validated_data):
        validated_data['posted_by'] = self.context['request'].user
        return super().create(validated_data)


class JobListingSerializer(serializers.ModelSerializer):
    """Serializer for JobListing model"""
    posted_by_name = serializers.CharField(source='posted_by.get_full_name', read_only=True)
    
    class Meta:
        model = JobListing
        fields = '__all__'
        read_only_fields = ('posted_by',)
    
    def create(self, validated_data):
        validated_data['posted_by'] = self.context['request'].user
        return super().create(validated_data)


class AdBannerSerializer(serializers.ModelSerializer):
    """Serializer for AdBanner model"""
    
    class Meta:
        model = AdBanner
        fields = '__all__'


# Nearest Shops Serializer
class NearestShopSerializer(serializers.ModelSerializer):
    """Serializer for NearestShop model"""
    society_name = serializers.CharField(source='society.name', read_only=True)
    added_by_name = serializers.CharField(source='added_by.get_full_name', read_only=True)

    class Meta:
        model = NearestShop
        fields = '__all__'
        read_only_fields = ('added_by',)

    def create(self, validated_data):
        validated_data['added_by'] = self.context['request'].user
        return super().create(validated_data)


# Permission System Serializers
class UserRegistrationRequestSerializer(serializers.ModelSerializer):
    """Serializer for user registration requests"""
    society_name = serializers.CharField(source='society.name', read_only=True)
    employer_name = serializers.CharField(source='employer.get_full_name', read_only=True)
    flat_details = serializers.CharField(source='flat.__str__', read_only=True)
    reviewed_by_name = serializers.CharField(source='reviewed_by.get_full_name', read_only=True)
    
    class Meta:
        model = UserRegistrationRequest
        fields = ['id', 'first_name', 'last_name', 'email', 'phone_number', 'whatsapp_number',
                  'requested_role', 'society', 'flat', 'is_owner', 'employer',
                  'status', 'requested_at', 'society_name', 'employer_name',
                  'flat_details', 'reviewed_by_name']
        read_only_fields = ('status', 'reviewed_by', 'reviewed_at', 'created_user')
    
    def validate(self, attrs):
        requested_role = attrs.get('requested_role')
        flat = attrs.get('flat')
        employer = attrs.get('employer')
        
        # Validation for member registration
        if requested_role == 'MEMBER':
            if not flat:
                raise serializers.ValidationError("Flat is required for member registration")
            if employer:
                raise serializers.ValidationError("Employer should not be set for member registration")
        
        # Validation for staff registration
        elif requested_role == 'STAFF':
            if not employer:
                raise serializers.ValidationError("Employer is required for staff registration")
            if flat:
                raise serializers.ValidationError("Flat should not be set for staff registration")
        
        return attrs


class UserCreationSerializer(serializers.ModelSerializer):
    """Serializer for direct user creation by authorized roles"""
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)
    permissions = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        help_text="List of permission codenames to assign to the user"
    )
    
    class Meta:
        model = User
        fields = ('phone_number', 'email', 'first_name', 'last_name', 'whatsapp_number',
                 'password', 'password_confirm', 'role', 'society', 'permissions')
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError("Passwords don't match")
        
        # Validate role permissions
        user = self.context['request'].user
        target_role = attrs.get('role')
        
        if not user.can_create_user(target_role):
            raise serializers.ValidationError(f"You cannot create {target_role} users")
        
        # Society validation
        if target_role in ['SUB_ADMIN', 'MEMBER', 'STAFF']:
            if not attrs.get('society'):
                raise serializers.ValidationError("Society is required for this role")
            
            # Sub-admins can only create users in their own society
            if user.role == 'SUB_ADMIN' and attrs.get('society') != user.society:
                raise serializers.ValidationError("You can only create users in your own society")
        
        # Validate permissions
        permissions = attrs.get('permissions', [])
        if permissions and not user.can_assign_permissions():
            raise serializers.ValidationError("You don't have permission to assign custom permissions")
        
        if permissions:
            assignable_permissions = user.get_assignable_permissions()
            assignable_codes = list(assignable_permissions.values_list('codename', flat=True))
            
            invalid_permissions = [p for p in permissions if p not in assignable_codes]
            if invalid_permissions:
                raise serializers.ValidationError(
                    f"You cannot assign these permissions: {', '.join(invalid_permissions)}"
                )
        
        return attrs
    
    def create(self, validated_data):
        permissions = validated_data.pop('permissions', [])
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        
        # Assign custom permissions
        if permissions:
            creator = self.context['request'].user
            for perm_code in permissions:
                try:
                    permission = Permission.objects.get(codename=perm_code)
                    UserPermission.objects.create(
                        user=user,
                        permission=permission,
                        granted=True,
                        granted_by=creator
                    )
                except Permission.DoesNotExist:
                    pass  # Skip invalid permissions
        
        return user


class PermissionSerializer(serializers.ModelSerializer):
    """Serializer for Permission model"""
    
    class Meta:
        model = Permission
        fields = '__all__'


class RolePermissionSerializer(serializers.ModelSerializer):
    """Serializer for RolePermission model"""
    permission_name = serializers.CharField(source='permission.name', read_only=True)
    
    class Meta:
        model = RolePermission
        fields = '__all__'


class UserPermissionSerializer(serializers.ModelSerializer):
    """Serializer for UserPermission model"""
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    permission_name = serializers.CharField(source='permission.name', read_only=True)
    granted_by_name = serializers.CharField(source='granted_by.get_full_name', read_only=True)
    
    class Meta:
        model = UserPermission
        fields = '__all__'
        read_only_fields = ('granted_by', 'granted_at')


# OTP Authentication Serializers
class OTPRequestSerializer(serializers.Serializer):
    """Serializer for requesting OTP"""
    phone_number = serializers.CharField(max_length=20)
    purpose = serializers.ChoiceField(choices=OTPVerification.PURPOSE_CHOICES, default='LOGIN')
    
    def validate_phone_number(self, value):
        # Remove any spaces or special characters
        phone_number = ''.join(filter(str.isdigit, value))
        
        # Basic validation for Indian phone numbers
        if len(phone_number) != 10:
            raise serializers.ValidationError("Phone number must be 10 digits")
        
        return phone_number
    
    def validate(self, attrs):
        phone_number = attrs.get('phone_number')
        purpose = attrs.get('purpose')
        
        # For login, check if user exists and is approved
        if purpose == 'LOGIN':
            try:
                user = User.objects.get(phone_number=phone_number)
                if not user.is_active:
                    raise serializers.ValidationError("User account is disabled")
                if user.status != 'APPROVED':
                    raise serializers.ValidationError("User account is not approved yet")
                attrs['user'] = user
            except User.DoesNotExist:
                raise serializers.ValidationError("No account found with this phone number")
        
        return attrs


class OTPVerifySerializer(serializers.Serializer):
    """Serializer for verifying OTP"""
    phone_number = serializers.CharField(max_length=20)
    otp_code = serializers.CharField(max_length=6)
    purpose = serializers.ChoiceField(choices=OTPVerification.PURPOSE_CHOICES, default='LOGIN')
    
    def validate_phone_number(self, value):
        # Remove any spaces or special characters
        phone_number = ''.join(filter(str.isdigit, value))
        
        if len(phone_number) != 10:
            raise serializers.ValidationError("Phone number must be 10 digits")
        
        return phone_number
    
    def validate_otp_code(self, value):
        if len(value) != 6 or not value.isdigit():
            raise serializers.ValidationError("OTP must be 6 digits")
        return value
    
    def validate(self, attrs):
        phone_number = attrs.get('phone_number')
        otp_code = attrs.get('otp_code')
        purpose = attrs.get('purpose')
        
        # Find the latest valid OTP
        try:
            otp = OTPVerification.objects.filter(
                phone_number=phone_number,
                otp_code=otp_code,
                purpose=purpose,
                is_verified=False
            ).latest('created_at')
            
            if otp.is_expired():
                raise serializers.ValidationError("OTP has expired. Please request a new one.")
            
            attrs['otp'] = otp
            
            # For login, get the user
            if purpose == 'LOGIN' and otp.user:
                attrs['user'] = otp.user
            
        except OTPVerification.DoesNotExist:
            raise serializers.ValidationError("Invalid OTP or OTP has expired")
        
        return attrs


class OTPVerificationSerializer(serializers.ModelSerializer):
    """Serializer for OTP verification model"""
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    
    class Meta:
        model = OTPVerification
        fields = ('id', 'phone_number', 'purpose', 'is_verified', 'created_at', 
                 'expires_at', 'verified_at', 'user', 'user_name')
        read_only_fields = ('id', 'created_at', 'expires_at', 'verified_at')


# Enhanced Staff Management Serializers
class StaffDocumentSerializer(serializers.ModelSerializer):
    """Serializer for StaffDocument model"""
    uploaded_by_name = serializers.CharField(source='uploaded_by.get_full_name', read_only=True)

    class Meta:
        model = StaffDocument
        fields = '__all__'
        read_only_fields = ('uploaded_by',)

    def create(self, validated_data):
        validated_data['uploaded_by'] = self.context['request'].user
        return super().create(validated_data)


class StaffProfileSerializer(serializers.ModelSerializer):
    """Serializer for StaffProfile model"""
    user_info = UserProfileSerializer(source='user', read_only=True)
    documents = StaffDocumentSerializer(many=True, read_only=True)

    class Meta:
        model = StaffProfile
        fields = '__all__'


# Enhanced Society and Flat Management Serializers
class SocietyPhotoSerializer(serializers.ModelSerializer):
    """Serializer for SocietyPhoto model"""
    uploaded_by_name = serializers.CharField(source='uploaded_by.get_full_name', read_only=True)

    class Meta:
        model = SocietyPhoto
        fields = '__all__'
        read_only_fields = ('uploaded_by',)

    def create(self, validated_data):
        validated_data['uploaded_by'] = self.context['request'].user
        return super().create(validated_data)


class SocietyDocumentSerializer(serializers.ModelSerializer):
    """Serializer for SocietyDocument model"""
    uploaded_by_name = serializers.CharField(source='uploaded_by.get_full_name', read_only=True)

    class Meta:
        model = SocietyDocument
        fields = '__all__'
        read_only_fields = ('uploaded_by',)

    def create(self, validated_data):
        validated_data['uploaded_by'] = self.context['request'].user
        return super().create(validated_data)


class SocietyFacilitySerializer(serializers.ModelSerializer):
    """Serializer for SocietyFacility model"""

    class Meta:
        model = SocietyFacility
        fields = '__all__'




# Visit Pass Serializer
class VisitPassSerializer(serializers.ModelSerializer):
    """Serializer for the VisitPass model"""
    visiting_flat_details = serializers.CharField(source='visiting_flat.__str__', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)

    class Meta:
        model = VisitPass
        fields = '__all__'
        read_only_fields = ('created_by', 'pass_id')

    def create(self, validated_data):
        import random
        import string
        # Generate a unique pass_id
        validated_data['pass_id'] = f"GP-{''.join(random.choices(string.digits, k=4))}"
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


# Pre-Approved Entry Serializer
class PreApprovedEntrySerializer(serializers.ModelSerializer):
    """Serializer for the PreApprovedEntry model"""
    flat_details = serializers.CharField(source='flat.__str__', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)

    class Meta:
        model = PreApprovedEntry
        fields = '__all__'
        read_only_fields = ('created_by',)

    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


# Module Management Serializers
class ModuleSerializer(serializers.ModelSerializer):
    """Serializer for Module model"""
    class Meta:
        model = Module
        fields = '__all__'


class SocietySubscriptionSerializer(serializers.ModelSerializer):
    """Serializer for SocietySubscription model"""
    society_name = serializers.CharField(source='society.name', read_only=True)
    module_name = serializers.CharField(source='module.name', read_only=True)

    class Meta:
        model = SocietySubscription
        fields = '__all__'