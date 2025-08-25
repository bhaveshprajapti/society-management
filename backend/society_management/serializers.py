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
            attrs['user'] = user
        else:
            raise serializers.ValidationError('Must include phone number and password')
        
        return attrs


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for user profile"""
    society_name = serializers.CharField(source='society.name', read_only=True)
    
    class Meta:
        model = User
        fields = ('id', 'phone_number', 'email', 'first_name', 'last_name', 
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


class FlatSerializer(serializers.ModelSerializer):
    """Serializer for Flat model"""
    society_name = serializers.CharField(source='society.name', read_only=True)
    owner_name = serializers.CharField(source='owner.get_full_name', read_only=True)
    tenant_name = serializers.CharField(source='tenant.get_full_name', read_only=True)
    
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