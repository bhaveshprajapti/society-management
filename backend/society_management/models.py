from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models
from decimal import Decimal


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
    
    phone_number = models.CharField(max_length=20, unique=True)
    profile_picture = models.CharField(max_length=255, null=True, blank=True, help_text="URL/path to image")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='MEMBER')
    society = models.ForeignKey('Society', on_delete=models.CASCADE, null=True, blank=True)
    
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
    society = models.ForeignKey(Society, on_delete=models.CASCADE, related_name='flats')
    owner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='owned_flats')
    tenant = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='rented_flats')
    block_number = models.CharField(max_length=20, help_text='e.g., "A", "Wing-C"')
    flat_number = models.CharField(max_length=20, help_text='e.g., "101", "G-504"')
    type = models.CharField(max_length=50, help_text='e.g., "2BHK", "3BHK"')
    area_sqft = models.IntegerField(null=True, blank=True)
    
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
