from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models
from decimal import Decimal
from django.utils import timezone


class CustomUserManager(UserManager):
    """Custom user manager for phone number authentication"""
    
    def create_user(self, phone_number, email=None, password=None, **extra_fields):
        if not phone_number:
            raise ValueError('The Phone Number field must be set')
        
        extra_fields.setdefault('username', phone_number)
        user = self.model(phone_number=phone_number, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, phone_number, email=None, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', 'ADMIN')
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        
        return self.create_user(phone_number, email, password, **extra_fields)


class User(AbstractUser):
    """Stores all users of the platform (Admins, Sub-Admins, Members, Staff)"""
    
    ROLE_CHOICES = [
        ('ADMIN', 'Admin'),
        ('SUB_ADMIN', 'Sub Admin'),
        ('MEMBER', 'Member'),
        ('STAFF', 'Staff'),
    ]
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending Approval'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('SUSPENDED', 'Suspended'),
    ]
    
    phone_number = models.CharField(max_length=20, unique=True)
    whatsapp_number = models.CharField(max_length=20, blank=True, null=True, help_text="WhatsApp number for notifications")
    profile_picture = models.CharField(max_length=255, null=True, blank=True, help_text="URL/path to image")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='MEMBER')
    society = models.ForeignKey('Society', on_delete=models.CASCADE, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_by = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='created_users')
    approved_by = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_users')
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Override username to make it optional
    username = models.CharField(max_length=150, unique=True, null=True, blank=True)
    
    objects = CustomUserManager()
    
    USERNAME_FIELD = 'phone_number'
    REQUIRED_FIELDS = ['email', 'first_name', 'last_name']
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.phone_number})"
    
    def save(self, *args, **kwargs):
        if not self.username:
            self.username = self.phone_number
        super().save(*args, **kwargs)
    
    def can_create_user(self, target_role):
        """Check if current user can create a user with target_role"""
        permissions = {
            'ADMIN': ['ADMIN', 'SUB_ADMIN'],
            'SUB_ADMIN': ['MEMBER', 'STAFF'], # Sub-Admins can now create members and staff
            'MEMBER': ['STAFF'],  # Members can create staff for their house
        }
        return target_role in permissions.get(self.role, [])
    
    def can_approve_user(self, user_to_approve):
        """Check if current user can approve the given user"""
        if self.role == 'ADMIN':
            return True
        elif self.role == 'SUB_ADMIN':
            return (user_to_approve.role in ['MEMBER', 'STAFF'] and 
                   user_to_approve.society == self.society)
        return False
    
    def can_assign_permissions(self):
        """Check if user can assign permissions to other users"""
        return self.role in ['ADMIN', 'SUB_ADMIN']
    
    def get_assignable_permissions(self):
        """Get list of permissions this user can assign to others"""
        if self.role == 'ADMIN':
            return Permission.objects.all()
        elif self.role == 'SUB_ADMIN':
            # Sub-admins can assign society-level permissions
            return Permission.objects.filter(codename__in=[
                'manage_society_data', 'approve_members', 'manage_staff',
                'view_reports', 'manage_amenities', 'manage_notices',
                'manage_billing', 'raise_complaints'
            ])
        return Permission.objects.none()


class Society(models.Model):
    """Represents a single residential society"""
    name = models.CharField(max_length=255)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    registration_number = models.CharField(max_length=100, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Societies"
    
    def __str__(self):
        return self.name


class Flat(models.Model):
    """Represents an individual unit (flat/apartment) within a society"""

    LISTING_STATUS_CHOICES = [
        ('FOR_RENT', 'For Rent'),
        ('FOR_SALE', 'For Sale'),
        ('NOT_LISTED', 'Not Listed'),
    ]

    FURNISHING_CHOICES = [
        ('FURNISHED', 'Furnished'),
        ('SEMI_FURNISHED', 'Semi-Furnished'),
        ('UNFURNISHED', 'Unfurnished'),
    ]

    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='flats')
    owner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='owned_flats')
    tenant = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='rented_flats')
    block_number = models.CharField(max_length=20, help_text='e.g., "A", "Wing-C"')
    flat_number = models.CharField(max_length=20, help_text='e.g., "101", "G-504"')
    type = models.CharField(max_length=50, help_text='e.g., "2BHK", "3BHK"')
    area_sqft = models.IntegerField(null=True, blank=True)

    # New fields for Business/Marketplace listing
    listing_status = models.CharField(max_length=20, choices=LISTING_STATUS_CHOICES, default='NOT_LISTED')
    price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, help_text="Rent per month or sale price")
    description = models.TextField(null=True, blank=True)
    terms_and_conditions = models.TextField(null=True, blank=True)
    furnishing = models.CharField(max_length=20, choices=FURNISHING_CHOICES, null=True, blank=True)
    bachelors_allowed = models.BooleanField(default=False)
    listed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='listed_flats')
    listed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        unique_together = ['society', 'block_number', 'flat_number']
    
    def __str__(self):
        return f"{self.society.name} - {self.block_number}/{self.flat_number}"


class Vehicle(models.Model):
    """Stores vehicle details for members"""
    
    VEHICLE_TYPES = [
        ('CAR', 'Car'),
        ('BIKE', 'Bike'),
    ]
    
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='vehicles')
    flat = models.ForeignKey(Flat, on_delete=models.CASCADE, related_name='vehicles')
    vehicle_number = models.CharField(max_length=20, unique=True)
    type = models.CharField(max_length=20, choices=VEHICLE_TYPES)
    
    def __str__(self):
        return f"{self.vehicle_number} ({self.owner.first_name})"


class MaintenanceBill(models.Model):
    """Records individual monthly maintenance bills for each flat"""

    BILL_TYPE_CHOICES = [
        ('MAINTENANCE', 'Maintenance'),
        ('GENERAL', 'General'),
    ]
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PAID', 'Paid'),
        ('OVERDUE', 'Overdue'),
    ]
    
    PAYMENT_MODE_CHOICES = [
        ('ONLINE', 'Online'),
        ('OFFLINE', 'Offline'),
    ]
    
    flat = models.ForeignKey(Flat, on_delete=models.CASCADE, related_name='maintenance_bills')
    bill_type = models.CharField(max_length=20, choices=BILL_TYPE_CHOICES, default='MAINTENANCE')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    due_date = models.DateField()
    billing_period_start = models.DateField()
    billing_period_end = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    payment_mode = models.CharField(max_length=20, choices=PAYMENT_MODE_CHOICES, null=True, blank=True)
    transaction_id = models.CharField(max_length=255, null=True, blank=True)
    paid_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.flat} - {self.billing_period_start} to {self.billing_period_end}"


class CommonExpense(models.Model):
    """Stores shared expenses like festival costs"""
    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='common_expenses')
    title = models.CharField(max_length=255)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_expenses')
    invoice_attachment = models.CharField(max_length=255, null=True, blank=True, help_text="URL/path to invoice file")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.society.name} - {self.title}"
    
    def split_expense(self):
        """Split the expense among all flats in the society"""
        flats = self.society.flats.all()
        if flats.exists():
            amount_per_flat = self.total_amount / flats.count()
            for flat in flats:
                CommonExpenseSplit.objects.get_or_create(
                    common_expense=self,
                    flat=flat,
                    defaults={'amount_due': amount_per_flat}
                )


class CommonExpenseSplit(models.Model):
    """Links a common expense to each flat and tracks its payment status"""
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PAID', 'Paid'),
    ]
    
    common_expense = models.ForeignKey(CommonExpense, on_delete=models.CASCADE, related_name='splits')
    flat = models.ForeignKey(Flat, on_delete=models.CASCADE, related_name='expense_splits')
    amount_due = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    paid_date = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        unique_together = ['common_expense', 'flat']
    
    def __str__(self):
        return f"{self.common_expense.title} - {self.flat}"


class Notice(models.Model):
    """For global and society-specific announcements"""
    title = models.CharField(max_length=255)
    content = models.TextField()
    posted_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notices')
    society = models.ForeignKey(Society, on_delete=models.CASCADE, null=True, blank=True, related_name='notices', help_text="Null for global notices")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.title


class Amenity(models.Model):
    """Lists the bookable amenities in a society"""
    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='amenities')
    name = models.CharField(max_length=100, help_text='e.g., "Clubhouse"')
    booking_rules = models.TextField(null=True, blank=True)
    
    class Meta:
        verbose_name_plural = "Amenities"
    
    def __str__(self):
        return f"{self.society.name} - {self.name}"


class AmenityBooking(models.Model):
    """Records booking requests from members"""
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]
    
    amenity = models.ForeignKey(Amenity, on_delete=models.CASCADE, related_name='bookings')
    booked_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='amenity_bookings')
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.amenity.name} - {self.booked_by.first_name} ({self.status})"


class VisitorLog(models.Model):
    """Tracks all visitors entering the society"""
    
    STATUS_CHOICES = [
        ('PRE_APPROVED', 'Pre-approved'),
        ('ENTERED', 'Entered'),
        ('EXITED', 'Exited'),
    ]
    
    name = models.CharField(max_length=255)
    phone_number = models.CharField(max_length=20)
    flat_to_visit = models.ForeignKey(Flat, on_delete=models.CASCADE, related_name='visitors')
    entry_time = models.DateTimeField(null=True, blank=True)
    exit_time = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PRE_APPROVED')
    pass_code = models.CharField(max_length=10, unique=True, help_text="for pinless entry")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.name} visiting {self.flat_to_visit}"


class Complaint(models.Model):
    """For raising and tracking service requests or complaints"""
    
    STATUS_CHOICES = [
        ('OPEN', 'Open'),
        ('IN_PROGRESS', 'In Progress'),
        ('RESOLVED', 'Resolved'),
    ]
    
    raised_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='complaints')
    flat = models.ForeignKey(Flat, on_delete=models.CASCADE, related_name='complaints')
    title = models.CharField(max_length=255)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN')
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_complaints', help_text="Staff member")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.title} - {self.raised_by.first_name}"


class MarketplaceListing(models.Model):
    """For members to list businesses, offers, etc."""
    
    STATUS_CHOICES = [
        ('PENDING_APPROVAL', 'Pending Approval'),
        ('ACTIVE', 'Active'),
        ('INACTIVE', 'Inactive'),
    ]
    
    posted_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='marketplace_listings')
    title = models.CharField(max_length=255)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING_APPROVAL')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.title


class JobListing(models.Model):
    """For job vacancies posted by members"""
    
    STATUS_CHOICES = [
        ('PENDING_APPROVAL', 'Pending Approval'),
        ('ACTIVE', 'Active'),
        ('INACTIVE', 'Inactive'),
    ]
    
    posted_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='job_listings')
    title = models.CharField(max_length=255)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING_APPROVAL')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.title


class AdBanner(models.Model):
    """Stores advertisement details"""
    
    PLACEMENT_CHOICES = [
        ('HOME_TOP', 'Home Top'),
        ('MARKETPLACE_BANNER', 'Marketplace Banner'),
    ]
    
    title = models.CharField(max_length=255, help_text="For internal reference")
    image_url = models.CharField(max_length=255)
    target_url = models.CharField(max_length=255, help_text="URL to redirect on click")
    placement_location = models.CharField(max_length=50, choices=PLACEMENT_CHOICES)
    is_active = models.BooleanField(default=True)
    start_date = models.DateField()
    end_date = models.DateField()
    
    def __str__(self):
        return self.title


class UserRegistrationRequest(models.Model):
    """Handles user registration requests that need approval"""
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]
    
    ROLE_CHOICES = [
        ('MEMBER', 'Member'),
        ('STAFF', 'Staff'),
    ]
    
    # User details
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone_number = models.CharField(max_length=20)
    whatsapp_number = models.CharField(max_length=20, blank=True, null=True)
    requested_role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    society = models.ForeignKey(Society, on_delete=models.CASCADE)
    
    # For members - flat details
    flat = models.ForeignKey(Flat, on_delete=models.CASCADE, null=True, blank=True)
    is_owner = models.BooleanField(default=False, help_text="True if owner, False if tenant")
    
    # For staff - employer details
    employer = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, 
                               related_name='staff_requests', help_text="Member who is hiring this staff")
    
    # Request tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    requested_at = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name='reviewed_requests')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(null=True, blank=True)
    
    # Created user reference (after approval)
    created_user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True,
                                      related_name='registration_request')
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.requested_role} ({self.status})"
    
    def approve(self, approved_by):
        """Approve the registration request and create the user"""
        if self.status != 'PENDING':
            raise ValueError("Only pending requests can be approved")
        
        # Create the user
        user = User.objects.create_user(
            phone_number=self.phone_number,
            whatsapp_number=self.whatsapp_number,
            email=self.email,
            first_name=self.first_name,
            last_name=self.last_name,
            role=self.requested_role,
            society=self.society,
            status='APPROVED',
            created_by=approved_by,
            approved_by=approved_by,
            approved_at=timezone.now()
        )
        
        # Set password (you might want to send this via SMS/email)
        user.set_password('temp123')  # Temporary password
        user.save()
        
        # Update flat ownership/tenancy for members
        if self.requested_role == 'MEMBER' and self.flat:
            if self.is_owner:
                self.flat.owner = user
            else:
                self.flat.tenant = user
            self.flat.save()
        
        # Update request status
        self.status = 'APPROVED'
        self.reviewed_by = approved_by
        self.reviewed_at = timezone.now()
        self.created_user = user
        self.save()
        
        return user
    
    def reject(self, rejected_by, reason):
        """Reject the registration request"""
        if self.status != 'PENDING':
            raise ValueError("Only pending requests can be rejected")
        
        self.status = 'REJECTED'
        self.reviewed_by = rejected_by
        self.reviewed_at = timezone.now()
        self.rejection_reason = reason
        self.save()


class Permission(models.Model):
    """Defines available permissions in the system"""
    name = models.CharField(max_length=100, unique=True)
    codename = models.CharField(max_length=100, unique=True)
    description = models.TextField(null=True, blank=True)
    
    def __str__(self):
        return self.name


class RolePermission(models.Model):
    """Maps roles to permissions"""
    role = models.CharField(max_length=20, choices=User.ROLE_CHOICES)
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE)
    
    class Meta:
        unique_together = ['role', 'permission']
    
    def __str__(self):
        return f"{self.role} - {self.permission.name}"


class UserPermission(models.Model):
    """Individual user permissions (overrides role permissions)"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='custom_permissions')
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE)
    granted = models.BooleanField(default=True, help_text="True to grant, False to revoke")
    granted_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='granted_permissions')
    granted_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'permission']
    
    def __str__(self):
        status = "Granted" if self.granted else "Revoked"
        return f"{self.user} - {self.permission.name} ({status})"


class OTPVerification(models.Model):
    """Stores OTP for phone number verification"""
    
    PURPOSE_CHOICES = [
        ('LOGIN', 'Login'),
        ('REGISTRATION', 'Registration'),
        ('PASSWORD_RESET', 'Password Reset'),
    ]
    
    phone_number = models.CharField(max_length=20)
    otp_code = models.CharField(max_length=6)
    purpose = models.CharField(max_length=20, choices=PURPOSE_CHOICES, default='LOGIN')
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    verified_at = models.DateTimeField(null=True, blank=True)
    
    # Optional user reference (for existing users)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='otp_verifications')
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.phone_number} - {self.otp_code} ({self.purpose})"
    
    def is_expired(self):
        """Check if OTP is expired"""
        return timezone.now() > self.expires_at
    
    def verify(self):
        """Mark OTP as verified"""
        if self.is_expired():
            raise ValueError("OTP has expired")
        if self.is_verified:
            raise ValueError("OTP already verified")
        
        self.is_verified = True
        self.verified_at = timezone.now()
        self.save()
        return True
    
    @classmethod
    def generate_otp(cls, phone_number, purpose='LOGIN', user=None):
        """Generate a new OTP for phone number"""
        import random
        from datetime import timedelta
        
        # Generate 6-digit OTP
        otp_code = str(random.randint(100000, 999999))
        
        # Set expiry time (5 minutes from now)
        expires_at = timezone.now() + timedelta(minutes=5)
        
        # Invalidate any existing OTPs for this phone number and purpose
        cls.objects.filter(
            phone_number=phone_number,
            purpose=purpose,
            is_verified=False
        ).update(is_verified=True)  # Mark as used
        
        # Create new OTP
        otp = cls.objects.create(
            phone_number=phone_number,
            otp_code=otp_code,
            purpose=purpose,
            expires_at=expires_at,
            user=user
        )
        
        return otp


# Enhanced Staff Management Models
class StaffProfile(models.Model):
    """Extended profile for staff members"""
    
    DEPARTMENT_CHOICES = [
        ('SECURITY', 'Security'),
        ('HOUSEKEEPING', 'Housekeeping'),
        ('MAINTENANCE', 'Maintenance'),
        ('GARDENING', 'Gardening'),
        ('ADMINISTRATION', 'Administration'),
    ]
    
    DESIGNATION_CHOICES = [
        ('SECURITY_GUARD', 'Security Guard'),
        ('SUPERVISOR', 'Supervisor'),
        ('TECHNICIAN', 'Technician'),
        ('CLEANER', 'Cleaner'),
        ('GARDENER', 'Gardener'),
        ('MANAGER', 'Manager'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='staff_profile')
    employee_id = models.CharField(max_length=20, unique=True)
    department = models.CharField(max_length=20, choices=DEPARTMENT_CHOICES)
    designation = models.CharField(max_length=20, choices=DESIGNATION_CHOICES)
    joining_date = models.DateField()
    basic_salary = models.DecimalField(max_digits=10, decimal_places=2)
    photo = models.CharField(max_length=255, null=True, blank=True, help_text="URL/path to staff photo")
    address = models.TextField()
    emergency_contact_name = models.CharField(max_length=100)
    emergency_contact_phone = models.CharField(max_length=20)
    aadhar_number = models.CharField(max_length=12, null=True, blank=True)
    pan_number = models.CharField(max_length=10, null=True, blank=True)
    bank_account_number = models.CharField(max_length=20, null=True, blank=True)
    bank_ifsc = models.CharField(max_length=11, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.employee_id}"


class StaffDocument(models.Model):
    """Staff documents storage"""
    
    DOCUMENT_TYPES = [
        ('AADHAR', 'Aadhar Card'),
        ('PAN', 'PAN Card'),
        ('PHOTO', 'Passport Photo'),
        ('RESUME', 'Resume'),
        ('CONTRACT', 'Employment Contract'),
        ('POLICE_VERIFICATION', 'Police Verification'),
        ('MEDICAL_CERTIFICATE', 'Medical Certificate'),
    ]
    
    staff_profile = models.ForeignKey(StaffProfile, on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPES)
    document_name = models.CharField(max_length=255)
    file_url = models.CharField(max_length=255)
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['staff_profile', 'document_type']
    
    def __str__(self):
        return f"{self.staff_profile.user.get_full_name()} - {self.document_type}"


class StaffShift(models.Model):
    """Staff shift management"""
    
    SHIFT_TYPES = [
        ('MORNING', 'Morning Shift'),
        ('EVENING', 'Evening Shift'),
        ('NIGHT', 'Night Shift'),
        ('GENERAL', 'General Shift'),
    ]
    
    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='shifts')
    shift_name = models.CharField(max_length=50)
    shift_type = models.CharField(max_length=20, choices=SHIFT_TYPES)
    start_time = models.TimeField()
    end_time = models.TimeField()
    days_of_week = models.JSONField(help_text="List of weekday numbers: 0=Monday, 6=Sunday")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.society.name} - {self.shift_name}"


class StaffShiftAssignment(models.Model):
    """Assign staff to shifts"""
    staff = models.ForeignKey(User, on_delete=models.CASCADE, related_name='shift_assignments')
    shift = models.ForeignKey(StaffShift, on_delete=models.CASCADE, related_name='assignments')
    assigned_date = models.DateField()
    is_active = models.BooleanField(default=True)
    assigned_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assigned_shifts')
    
    class Meta:
        unique_together = ['staff', 'shift', 'assigned_date']
    
    def __str__(self):
        return f"{self.staff.get_full_name()} - {self.shift.shift_name} ({self.assigned_date})"


class StaffAttendance(models.Model):
    """Staff attendance tracking"""
    
    STATUS_CHOICES = [
        ('PRESENT', 'Present'),
        ('ABSENT', 'Absent'),
        ('LATE', 'Late'),
        ('HALF_DAY', 'Half Day'),
        ('ON_LEAVE', 'On Leave'),
    ]
    
    staff = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attendance_records')
    date = models.DateField()
    shift = models.ForeignKey(StaffShift, on_delete=models.CASCADE)
    check_in_time = models.TimeField(null=True, blank=True)
    check_out_time = models.TimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ABSENT')
    overtime_hours = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    notes = models.TextField(null=True, blank=True)
    marked_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='marked_attendance')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['staff', 'date', 'shift']
    
    def __str__(self):
        return f"{self.staff.get_full_name()} - {self.date} ({self.status})"


class StaffSalary(models.Model):
    """Staff salary management"""
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PAID', 'Paid'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    staff = models.ForeignKey(User, on_delete=models.CASCADE, related_name='salary_records')
    month = models.DateField(help_text="First day of the salary month")
    basic_salary = models.DecimalField(max_digits=10, decimal_places=2)
    overtime_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    bonus = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    deductions = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    net_salary = models.DecimalField(max_digits=10, decimal_places=2)
    days_worked = models.IntegerField(default=0)
    overtime_hours = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    payment_date = models.DateField(null=True, blank=True)
    payment_mode = models.CharField(max_length=20, default='BANK_TRANSFER')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    processed_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='processed_salaries')
    notes = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['staff', 'month']
    
    def __str__(self):
        return f"{self.staff.get_full_name()} - {self.month.strftime('%B %Y')}"
    
    def calculate_net_salary(self):
        """Calculate net salary"""
        self.net_salary = self.basic_salary + self.overtime_amount + self.bonus - self.deductions
        return self.net_salary


# Enhanced Society Management Models
class SocietyPhoto(models.Model):
    """Society photos and images"""
    
    CATEGORY_CHOICES = [
        ('EXTERIOR', 'Exterior'),
        ('INTERIOR', 'Interior'),
        ('AMENITIES', 'Amenities'),
        ('EVENTS', 'Events'),
        ('FACILITIES', 'Facilities'),
    ]
    
    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='photos')
    photo_url = models.CharField(max_length=255)
    caption = models.CharField(max_length=255, null=True, blank=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    is_primary = models.BooleanField(default=False)
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.society.name} - {self.category}"


class SocietyDocument(models.Model):
    """Society documents management"""
    
    DOCUMENT_TYPES = [
        ('REGISTRATION', 'Registration Certificate'),
        ('NOC', 'No Objection Certificate'),
        ('INSURANCE', 'Insurance Policy'),
        ('BYLAWS', 'Society Bylaws'),
        ('AUDIT_REPORT', 'Audit Report'),
        ('TAX_DOCUMENTS', 'Tax Documents'),
        ('LEGAL', 'Legal Documents'),
    ]
    
    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPES)
    document_name = models.CharField(max_length=255)
    file_url = models.CharField(max_length=255)
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.society.name} - {self.document_type}"


class SocietyFacility(models.Model):
    """Society facilities and features"""
    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='facilities')
    name = models.CharField(max_length=100)
    description = models.TextField(null=True, blank=True)
    is_available = models.BooleanField(default=True)
    
    class Meta:
        verbose_name_plural = "Society Facilities"
    
    def __str__(self):
        return f"{self.society.name} - {self.name}"


# Enhanced Flat Management Models
class FlatPhoto(models.Model):
    """Flat photos"""
    flat = models.ForeignKey(Flat, on_delete=models.CASCADE, related_name='photos')
    photo_url = models.CharField(max_length=255)


class VisitPass(models.Model):
    """Model for Visitor Passes"""

    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('EXPIRED', 'Expired'),
        ('USED', 'Used'),
    ]

    pass_id = models.CharField(max_length=20, unique=True)
    visitor_name = models.CharField(max_length=255)
    visiting_flat = models.ForeignKey(Flat, on_delete=models.CASCADE, related_name='visit_passes')
    purpose = models.CharField(max_length=255)
    valid_from = models.DateTimeField()
    valid_to = models.DateTimeField()
    qr_code = models.CharField(max_length=255, null=True, blank=True, help_text="URL/path to QR code image")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_visit_passes')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.pass_id} - {self.visitor_name}"


class PreApprovedEntry(models.Model):
    """Model for Pre-Approved Entries"""

    ENTRY_TYPE_CHOICES = [
        ('CAB', 'Cab'),
        ('DELIVERY', 'Delivery'),
        ('GUEST', 'Guest'),
        ('OTHER', 'Other'),
    ]

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('USED', 'Used'),
    ]

    entry_type = models.CharField(max_length=20, choices=ENTRY_TYPE_CHOICES)
    flat = models.ForeignKey(Flat, on_delete=models.CASCADE, related_name='pre_approved_entries')
    start_date = models.DateField()
    end_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    cab_company = models.CharField(max_length=100, null=True, blank=True)
    cab_number = models.CharField(max_length=20, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_pre_approved_entries')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_entry_type_display()} for {self.flat}"


# Nearest Shops/Services Model
class NearestShop(models.Model):
    """Stores data about nearest shops and services added by staff or admin"""

    CATEGORY_CHOICES = [
        ('GROCERY', 'Grocery Store'),
        ('PHARMACY', 'Pharmacy'),
        ('RESTAURANT', 'Restaurant'),
        ('HOSPITAL', 'Hospital/Clinic'),
        ('SCHOOL', 'School'),
        ('ATM', 'ATM'),
        ('OTHER', 'Other'),
    ]

    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='nearest_shops')
    name = models.CharField(max_length=255)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    address = models.TextField()
    phone_number = models.CharField(max_length=20, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    added_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='added_shops')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.category}) - {self.society.name}"


# Pay-per-use Module Management
class Module(models.Model):
    """Defines a feature module that can be subscribed to"""
    name = models.CharField(max_length=100, unique=True)
    codename = models.CharField(max_length=50, unique=True)
    description = models.TextField(null=True, blank=True)

    def __str__(self):
        return self.name


class SocietySubscription(models.Model):
    """Links a society to the modules it has subscribed to"""
    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='subscriptions')
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='subscriptions')
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ['society', 'module']

    def __str__(self):
        return f"{self.society.name} - {self.module.name}"

class ParkingSlot(models.Model):
    """Parking slot management"""
    
    SLOT_TYPES = [
        ('CAR', 'Car Parking'),
        ('BIKE', 'Bike Parking'),
    ]
    
    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='parking_slots')
    slot_number = models.CharField(max_length=20)
    slot_type = models.CharField(max_length=10, choices=SLOT_TYPES)
    flat = models.ForeignKey(Flat, on_delete=models.SET_NULL, null=True, blank=True, related_name='parking_slots')
    is_occupied = models.BooleanField(default=False)
    monthly_rent = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    
    class Meta:
        unique_together = ['society', 'slot_number']
    
    def __str__(self):
        return f"{self.society.name} - {self.slot_number} ({self.slot_type})"


class UtilityMeter(models.Model):
    """Utility meter tracking"""
    
    METER_TYPES = [
        ('ELECTRICITY', 'Electricity'),
        ('WATER', 'Water'),
        ('GAS', 'Gas'),
    ]
    
    flat = models.ForeignKey(Flat, on_delete=models.CASCADE, related_name='utility_meters')
    meter_type = models.CharField(max_length=20, choices=METER_TYPES)
    meter_number = models.CharField(max_length=50)
    connection_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ['flat', 'meter_type']
    
    def __str__(self):
        return f"{self.flat} - {self.meter_type} ({self.meter_number})"


# Enhanced Amenity Management Models
class AmenityPhoto(models.Model):
    """Amenity photos"""
    amenity = models.ForeignKey(Amenity, on_delete=models.CASCADE, related_name='photos')
    photo_url = models.CharField(max_length=255)
    caption = models.CharField(max_length=255, null=True, blank=True)
    is_primary = models.BooleanField(default=False)
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.amenity.name} - Photo"


class AmenityAvailability(models.Model):
    """Amenity availability schedule"""
    amenity = models.ForeignKey(Amenity, on_delete=models.CASCADE, related_name='availability_schedule')
    day_of_week = models.IntegerField(help_text="0=Monday, 6=Sunday")
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_available = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ['amenity', 'day_of_week']
        verbose_name_plural = "Amenity Availabilities"
    
    def __str__(self):
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        return f"{self.amenity.name} - {days[self.day_of_week]}"


class AmenityPricing(models.Model):
    """Amenity pricing management"""
    
    USER_TYPES = [
        ('MEMBER', 'Society Member'),
        ('GUEST', 'Guest'),
    ]
    
    amenity = models.ForeignKey(Amenity, on_delete=models.CASCADE, related_name='pricing')
    user_type = models.CharField(max_length=10, choices=USER_TYPES)
    price_per_hour = models.DecimalField(max_digits=8, decimal_places=2)
    security_deposit = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ['amenity', 'user_type']
    
    def __str__(self):
        return f"{self.amenity.name} - {self.user_type} (₹{self.price_per_hour}/hr)"


# Financial Management Models
class SocietyAccount(models.Model):
    """Society bank accounts"""
    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='accounts')
    account_name = models.CharField(max_length=100)
    account_number = models.CharField(max_length=50)
    bank_name = models.CharField(max_length=100)
    branch_name = models.CharField(max_length=100)
    ifsc_code = models.CharField(max_length=11)
    current_balance = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    is_primary = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.society.name} - {self.account_name}"


class SocietyIncome(models.Model):
    """Society income tracking"""
    
    INCOME_SOURCES = [
        ('MAINTENANCE', 'Maintenance Fee'),
        ('AMENITY_BOOKING', 'Amenity Booking'),
        ('PARKING_RENT', 'Parking Rent'),
        ('PENALTY', 'Penalty/Fine'),
        ('INTEREST', 'Interest Income'),
        ('OTHER', 'Other Income'),
    ]
    
    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='income_records')
    source = models.CharField(max_length=20, choices=INCOME_SOURCES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateField()
    description = models.TextField()
    received_from = models.CharField(max_length=255, null=True, blank=True)
    account = models.ForeignKey(SocietyAccount, on_delete=models.CASCADE)
    recorded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.society.name} - {self.source} (₹{self.amount})"


class SocietyExpense(models.Model):
    """Society expense tracking"""
    
    EXPENSE_CATEGORIES = [
        ('UTILITIES', 'Utilities'),
        ('STAFF_SALARY', 'Staff Salary'),
        ('MAINTENANCE', 'Maintenance & Repairs'),
        ('SECURITY', 'Security Services'),
        ('CLEANING', 'Cleaning Services'),
        ('GARDENING', 'Gardening'),
        ('INSURANCE', 'Insurance'),
        ('LEGAL', 'Legal Expenses'),
        ('OFFICE', 'Office Expenses'),
        ('OTHER', 'Other Expenses'),
    ]
    
    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='expense_records')
    category = models.CharField(max_length=20, choices=EXPENSE_CATEGORIES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateField()
    description = models.TextField()
    vendor_name = models.CharField(max_length=255, null=True, blank=True)
    bill_number = models.CharField(max_length=100, null=True, blank=True)
    bill_attachment = models.CharField(max_length=255, null=True, blank=True)
    account = models.ForeignKey(SocietyAccount, on_delete=models.CASCADE)
    approved_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.society.name} - {self.category} (₹{self.amount})"


# Vendor Management Models
class Vendor(models.Model):
    """Vendor and service provider management"""
    
    SERVICE_TYPES = [
        ('PLUMBING', 'Plumbing'),
        ('ELECTRICAL', 'Electrical'),
        ('CLEANING', 'Cleaning'),
        ('SECURITY', 'Security'),
        ('GARDENING', 'Gardening'),
        ('MAINTENANCE', 'General Maintenance'),
        ('PEST_CONTROL', 'Pest Control'),
        ('PAINTING', 'Painting'),
        ('CARPENTRY', 'Carpentry'),
        ('OTHER', 'Other Services'),
    ]
    
    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='vendors')
    name = models.CharField(max_length=255)
    service_type = models.CharField(max_length=20, choices=SERVICE_TYPES)
    contact_person = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=20)
    email = models.EmailField(null=True, blank=True)
    address = models.TextField()
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    is_approved = models.BooleanField(default=False)
    added_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.name} - {self.service_type}"


class ServiceRequest(models.Model):
    """Service request management"""
    
    PRIORITY_CHOICES = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('EMERGENCY', 'Emergency'),
    ]
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('ASSIGNED', 'Assigned'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='service_requests')
    requested_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='service_requests')
    flat = models.ForeignKey(Flat, on_delete=models.CASCADE, null=True, blank=True)
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, null=True, blank=True)
    service_type = models.CharField(max_length=100)
    title = models.CharField(max_length=255)
    description = models.TextField()
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='MEDIUM')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    estimated_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    actual_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    scheduled_date = models.DateTimeField(null=True, blank=True)
    completed_date = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.title} - {self.status}"


# Event Management Models
class SocietyEvent(models.Model):
    """Society events management"""
    
    EVENT_TYPES = [
        ('FESTIVAL', 'Festival Celebration'),
        ('MEETING', 'Society Meeting'),
        ('WORKSHOP', 'Workshop/Seminar'),
        ('SPORTS', 'Sports Event'),
        ('CULTURAL', 'Cultural Event'),
        ('OTHER', 'Other Event'),
    ]
    
    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='events')
    title = models.CharField(max_length=255)
    description = models.TextField()
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES)
    event_date = models.DateTimeField()
    end_date = models.DateTimeField(null=True, blank=True)
    venue = models.CharField(max_length=255)
    organizer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='organized_events')
    max_participants = models.IntegerField(null=True, blank=True)
    registration_required = models.BooleanField(default=False)
    registration_fee = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.society.name} - {self.title}"


class EventRegistration(models.Model):
    """Event registration tracking"""
    event = models.ForeignKey(SocietyEvent, on_delete=models.CASCADE, related_name='registrations')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='event_registrations')
    registered_at = models.DateTimeField(auto_now_add=True)
    attended = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ['event', 'user']
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.event.title}"


class Meeting(models.Model):
    """Society meetings management"""
    
    MEETING_TYPES = [
        ('GENERAL', 'General Body Meeting'),
        ('COMMITTEE', 'Committee Meeting'),
        ('EMERGENCY', 'Emergency Meeting'),
        ('AGM', 'Annual General Meeting'),
    ]
    
    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='meetings')
    title = models.CharField(max_length=255)
    meeting_type = models.CharField(max_length=20, choices=MEETING_TYPES)
    agenda = models.TextField()
    meeting_date = models.DateTimeField()
    venue = models.CharField(max_length=255)
    organized_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='organized_meetings')
    minutes = models.TextField(null=True, blank=True)
    attendees = models.ManyToManyField(User, related_name='attended_meetings', blank=True)
    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.society.name} - {self.title}"