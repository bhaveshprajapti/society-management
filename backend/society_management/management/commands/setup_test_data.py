from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from society_management.models import *
from django.db import transaction
from decimal import Decimal

User = get_user_model()

class Command(BaseCommand):
    help = 'Setup test data for comprehensive API testing'

    def handle(self, *args, **options):
        with transaction.atomic():
            self.stdout.write('🔧 Setting up test data...')
            
            # Create test society
            society, created = Society.objects.get_or_create(
                name='Test Society',
                defaults={
                    'address': '123 Test Street',
                    'city': 'Test City',
                    'state': 'Test State',
                    'pincode': '123456',
                    'total_flats': 100,
                    'contact_number': '9999999999',
                    'email': 'society@test.com'
                }
            )
            if created:
                self.stdout.write('✅ Created test society')
            
            # Create test users for all roles
            test_users = [
                {
                    'phone_number': '9999999999',
                    'email': 'admin@test.com',
                    'first_name': 'Test',
                    'last_name': 'Admin',
                    'role': 'ADMIN',
                    'is_superuser': True,
                    'is_staff': True,
                    'status': 'APPROVED'
                },
                {
                    'phone_number': '8888888888',
                    'email': 'subadmin@test.com',
                    'first_name': 'Test',
                    'last_name': 'SubAdmin',
                    'role': 'SUB_ADMIN',
                    'society': society,
                    'status': 'APPROVED'
                },
                {
                    'phone_number': '7777777777',
                    'email': 'member@test.com',
                    'first_name': 'Test',
                    'last_name': 'Member',
                    'role': 'MEMBER',
                    'society': society,
                    'status': 'APPROVED'
                },
                {
                    'phone_number': '6666666666',
                    'email': 'staff@test.com',
                    'first_name': 'Test',
                    'last_name': 'Staff',
                    'role': 'STAFF',
                    'society': society,
                    'status': 'APPROVED'
                }
            ]
            
            for user_data in test_users:
                user, created = User.objects.get_or_create(
                    phone_number=user_data['phone_number'],
                    defaults=user_data
                )
                if created:
                    user.set_password('testpass123')
                    user.save()
                    self.stdout.write(f'✅ Created {user_data["role"]} user: {user.phone_number}')
                else:
                    # Update existing user
                    for key, value in user_data.items():
                        if key != 'phone_number':
                            setattr(user, key, value)
                    user.set_password('testpass123')
                    user.save()
                    self.stdout.write(f'🔄 Updated {user_data["role"]} user: {user.phone_number}')
            
            # Create test flats
            for i in range(1, 6):
                flat, created = Flat.objects.get_or_create(
                    flat_number=f'10{i}',
                    block_number='A',
                    society=society,
                    defaults={
                        'type': '2BHK',
                        'area_sqft': 1000,
                        'listing_status': 'NOT_LISTED'
                    }
                )
                if created:
                    self.stdout.write(f'✅ Created flat: {flat.block_number}/{flat.flat_number}')
            
            # Create test amenities
            amenities = [
                {'name': 'Swimming Pool', 'booking_fee': Decimal('500.00')},
                {'name': 'Gym', 'booking_fee': Decimal('200.00')},
                {'name': 'Club House', 'booking_fee': Decimal('1000.00')}
            ]
            
            for amenity_data in amenities:
                amenity, created = Amenity.objects.get_or_create(
                    name=amenity_data['name'],
                    society=society,
                    defaults={
                        'booking_rules': f'{amenity_data["name"]} available for booking by residents'
                    }
                )
                if created:
                    self.stdout.write(f'✅ Created amenity: {amenity.name}')
            
            # Create default permissions if they don't exist
            self.stdout.write('🔐 Setting up permissions...')
            from django.core.management import call_command
            try:
                call_command('create_default_permissions')
                self.stdout.write('✅ Permissions setup completed')
            except Exception as e:
                self.stdout.write(f'⚠️  Permission setup: {str(e)}')
            
            self.stdout.write(self.style.SUCCESS('🎉 Test data setup completed successfully!'))
            self.stdout.write('📋 Summary:')
            self.stdout.write(f'   - Society: {society.name}')
            self.stdout.write(f'   - Users: {User.objects.count()}')
            self.stdout.write(f'   - Flats: {Flat.objects.count()}')
            self.stdout.write(f'   - Amenities: {Amenity.objects.count()}')
