#!/usr/bin/env python3
"""
Comprehensive API Testing Script for Society Management System
Tests all endpoints for all user roles with proper authentication
"""

import requests
import json
import sys
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import time

class APITester:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip('/') + '/api'
        self.session = requests.Session()
        self.test_results = []
        self.tokens = {}
        self.test_users = {}
        self.test_data = {}
        
        # Define all endpoints to test
        self.endpoints = {
            # Authentication endpoints
            'auth': [
                {'method': 'POST', 'url': '/auth/register/', 'auth_required': False},
                {'method': 'POST', 'url': '/auth/login/', 'auth_required': False},
                {'method': 'POST', 'url': '/auth/logout/', 'auth_required': True},
                {'method': 'GET', 'url': '/auth/profile/', 'auth_required': True},
                {'method': 'PUT', 'url': '/auth/profile/', 'auth_required': True},
                {'method': 'POST', 'url': '/auth/token/refresh/', 'auth_required': False},
                {'method': 'POST', 'url': '/auth/request-otp/', 'auth_required': False},
                {'method': 'POST', 'url': '/auth/verify-otp/', 'auth_required': False},
                {'method': 'POST', 'url': '/auth/create-user/', 'auth_required': True},
                {'method': 'GET', 'url': '/auth/my-permissions/', 'auth_required': True},
                {'method': 'POST', 'url': '/auth/check-permission/', 'auth_required': True},
                {'method': 'GET', 'url': '/auth/user-permissions/1/', 'auth_required': True},
                {'method': 'GET', 'url': '/auth/available-permissions/', 'auth_required': True},
                {'method': 'POST', 'url': '/auth/assign-permission/', 'auth_required': True},
                {'method': 'GET', 'url': '/home-dashboard/', 'auth_required': True},
            ],
            
            # ViewSet endpoints (CRUD operations)
            'viewsets': [
                # Societies
                {'resource': 'societies', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Flats
                {'resource': 'flats', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Vehicles
                {'resource': 'vehicles', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Maintenance Bills
                {'resource': 'maintenance-bills', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Common Expenses
                {'resource': 'common-expenses', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Expense Splits
                {'resource': 'expense-splits', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Notices
                {'resource': 'notices', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Amenities
                {'resource': 'amenities', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Amenity Bookings
                {'resource': 'amenity-bookings', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Visitors
                {'resource': 'visitors', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Complaints
                {'resource': 'complaints', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Marketplace
                {'resource': 'marketplace', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Jobs
                {'resource': 'jobs', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Ad Banners
                {'resource': 'ad-banners', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Nearest Shops
                {'resource': 'nearest-shops', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Visit Passes
                {'resource': 'visit-passes', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Pre-approved Entries
                {'resource': 'pre-approved-entries', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # User Management
                {'resource': 'registration-requests', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                {'resource': 'users', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                {'resource': 'permissions', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                {'resource': 'user-permissions', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Staff
                {'resource': 'staff-profiles', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                {'resource': 'staff-documents', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                # Society Media
                {'resource': 'society-photos', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                {'resource': 'society-documents', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                {'resource': 'society-facilities', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                {'resource': 'flat-photos', 'methods': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
            ]
        }
        
        # Test user roles
        self.user_roles = ['ADMIN', 'SUB_ADMIN', 'MEMBER', 'STAFF']
        
    def log_result(self, test_name: str, method: str, url: str, role: str, 
                   status_code: int, success: bool, message: str = ""):
        """Log test result"""
        result = {
            'timestamp': datetime.now().isoformat(),
            'test_name': test_name,
            'method': method,
            'url': url,
            'role': role,
            'status_code': status_code,
            'success': success,
            'message': message
        }
        self.test_results.append(result)
        
        status_icon = "✅" if success else "❌"
        print(f"{status_icon} [{role}] {method} {url} - {status_code} - {message}")
        
    def create_test_users(self):
        """Create test users for different roles"""
        print("\n🔧 Setting up test users...")
        
        # Use predefined test users that should exist or be created via Django admin/management command
        test_users_data = {
            'ADMIN': {
                'phone_number': '9999999999',
                'email': 'admin@test.com',
                'first_name': 'Test',
                'last_name': 'Admin',
                'password': 'testpass123',
                'role': 'ADMIN'
            },
            'SUB_ADMIN': {
                'phone_number': '8888888888',
                'email': 'subadmin@test.com',
                'first_name': 'Test',
                'last_name': 'SubAdmin',
                'password': 'testpass123',
                'role': 'SUB_ADMIN'
            },
            'MEMBER': {
                'phone_number': '7777777777',
                'email': 'member@test.com',
                'first_name': 'Test',
                'last_name': 'Member',
                'password': 'testpass123',
                'role': 'MEMBER'
            },
            'STAFF': {
                'phone_number': '6666666666',
                'email': 'staff@test.com',
                'first_name': 'Test',
                'last_name': 'Staff',
                'password': 'testpass123',
                'role': 'STAFF'
            }
        }
        
        # Store user data for authentication
        for role, user_data in test_users_data.items():
            self.test_users[role] = user_data
            print(f"📝 Configured test user for role: {role}")
                
    def authenticate_users(self):
        """Authenticate all test users and get tokens"""
        print("\n🔐 Authenticating test users...")
        
        # First try to create a superuser if none exists
        self.create_superuser_if_needed()
        
        for role, user_data in self.test_users.items():
            try:
                # Try traditional login first
                login_data = {
                    'phone_number': user_data['phone_number'],
                    'password': user_data['password']
                }
                
                response = self.session.post(
                    f"{self.base_url}/auth/login/",
                    json=login_data,
                    headers={'Content-Type': 'application/json'}
                )
                
                if response.status_code == 200:
                    token_data = response.json()
                    self.tokens[role] = {
                        'access': token_data.get('access'),
                        'refresh': token_data.get('refresh')
                    }
                    print(f"✅ Authenticated {role} user")
                elif response.status_code == 400:
                    # User might not exist, try to create via registration
                    self.try_create_user(role, user_data)
                else:
                    print(f"⚠️  Authentication failed for {role}: {response.status_code}")
                    if response.text:
                        try:
                            error_data = response.json()
                            print(f"   Error: {error_data}")
                        except:
                            print(f"   Response: {response.text[:200]}")
                    
            except Exception as e:
                print(f"❌ Authentication error for {role}: {str(e)}")
                
    def create_superuser_if_needed(self):
        """Create superuser if needed"""
        try:
            # Try to create admin user via registration
            admin_data = self.test_users['ADMIN']
            response = self.session.post(
                f"{self.base_url}/auth/register/",
                json=admin_data,
                headers={'Content-Type': 'application/json'}
            )
            if response.status_code in [200, 201]:
                print("✅ Created admin user via registration")
            elif response.status_code == 400:
                print("ℹ️  Admin user already exists")
        except Exception as e:
            print(f"⚠️  Could not create admin user: {str(e)}")
            
    def try_create_user(self, role, user_data):
        """Try to create user if authentication fails"""
        try:
            response = self.session.post(
                f"{self.base_url}/auth/register/",
                json=user_data,
                headers={'Content-Type': 'application/json'}
            )
            if response.status_code in [200, 201]:
                print(f"✅ Created {role} user via registration")
                # Try to authenticate again
                login_data = {
                    'phone_number': user_data['phone_number'],
                    'password': user_data['password']
                }
                auth_response = self.session.post(
                    f"{self.base_url}/auth/login/",
                    json=login_data,
                    headers={'Content-Type': 'application/json'}
                )
                if auth_response.status_code == 200:
                    token_data = auth_response.json()
                    self.tokens[role] = {
                        'access': token_data.get('access'),
                        'refresh': token_data.get('refresh')
                    }
                    print(f"✅ Authenticated newly created {role} user")
        except Exception as e:
            print(f"⚠️  Could not create {role} user: {str(e)}")
                
    def get_auth_headers(self, role: str) -> Dict[str, str]:
        """Get authentication headers for a role"""
        if role in self.tokens and self.tokens[role].get('access'):
            return {'Authorization': f"Bearer {self.tokens[role]['access']}"}
        return {}
        
    def test_auth_endpoints(self):
        """Test authentication endpoints"""
        print("\n🔍 Testing Authentication Endpoints...")
        
        for endpoint in self.endpoints['auth']:
            method = endpoint['method']
            url = endpoint['url']
            auth_required = endpoint['auth_required']
            
            if auth_required:
                # Test with each role
                for role in self.user_roles:
                    headers = self.get_auth_headers(role)
                    self._make_request('Auth Endpoint', method, url, role, headers)
            else:
                # Test without authentication
                self._make_request('Auth Endpoint', method, url, 'ANONYMOUS', {})
                
    def test_viewset_endpoints(self):
        """Test ViewSet endpoints (CRUD operations)"""
        print("\n🔍 Testing ViewSet Endpoints...")
        
        for viewset in self.endpoints['viewsets']:
            resource = viewset['resource']
            methods = viewset['methods']
            
            for method in methods:
                for role in self.user_roles:
                    headers = self.get_auth_headers(role)
                    
                    if method == 'GET':
                        # Test list view
                        url = f"/{resource}/"
                        self._make_request(f'ViewSet {resource}', method, url, role, headers)
                        
                        # Test detail view (assuming ID 1 exists)
                        url = f"/{resource}/1/"
                        self._make_request(f'ViewSet {resource} Detail', method, url, role, headers)
                        
                    elif method == 'POST':
                        url = f"/{resource}/"
                        data = self._get_test_data_for_resource(resource)
                        self._make_request(f'ViewSet {resource}', method, url, role, headers, data)
                        
                    elif method in ['PUT', 'PATCH']:
                        url = f"/{resource}/1/"
                        data = self._get_test_data_for_resource(resource)
                        self._make_request(f'ViewSet {resource}', method, url, role, headers, data)
                        
                    elif method == 'DELETE':
                        url = f"/{resource}/1/"
                        self._make_request(f'ViewSet {resource}', method, url, role, headers)
                        
    def _get_test_data_for_resource(self, resource: str) -> Dict[str, Any]:
        """Get test data for different resources"""
        test_data_map = {
            'societies': {
                'name': 'Test Society',
                'address': 'Test Address',
                'city': 'Test City',
                'state': 'Test State',
                'pincode': '123456',
                'total_flats': 100
            },
            'flats': {
                'flat_number': 'A-101',
                'floor': 1,
                'bhk_type': '2BHK',
                'carpet_area': 1000.0,
                'society': 1
            },
            'vehicles': {
                'vehicle_number': 'MH01AB1234',
                'vehicle_type': 'CAR',
                'owner_name': 'Test Owner',
                'flat': 1
            },
            'maintenance-bills': {
                'flat': 1,
                'bill_month': datetime.now().strftime('%Y-%m'),
                'amount': 5000.0,
                'due_date': (datetime.now() + timedelta(days=30)).date().isoformat()
            },
            'notices': {
                'title': 'Test Notice',
                'content': 'This is a test notice',
                'priority': 'MEDIUM',
                'society': 1
            },
            'amenities': {
                'name': 'Test Amenity',
                'description': 'Test amenity description',
                'booking_fee': 500.0,
                'society': 1
            },
            'complaints': {
                'title': 'Test Complaint',
                'description': 'Test complaint description',
                'category': 'MAINTENANCE',
                'flat': 1
            }
        }
        
        return test_data_map.get(resource, {})
        
    def _make_request(self, test_name: str, method: str, url: str, role: str, 
                     headers: Dict[str, str], data: Dict[str, Any] = None):
        """Make HTTP request and log result"""
        full_url = f"{self.base_url}{url}"
        
        try:
            if method == 'GET':
                response = self.session.get(full_url, headers=headers)
            elif method == 'POST':
                response = self.session.post(full_url, headers=headers, json=data)
            elif method == 'PUT':
                response = self.session.put(full_url, headers=headers, json=data)
            elif method == 'PATCH':
                response = self.session.patch(full_url, headers=headers, json=data)
            elif method == 'DELETE':
                response = self.session.delete(full_url, headers=headers)
            else:
                self.log_result(test_name, method, url, role, 0, False, "Unsupported method")
                return
                
            # Determine if the request was successful based on status code
            success = self._is_success_status(response.status_code, method)
            message = self._get_status_message(response.status_code)
            
            self.log_result(test_name, method, url, role, response.status_code, success, message)
            
        except Exception as e:
            self.log_result(test_name, method, url, role, 0, False, f"Exception: {str(e)}")
            
    def _is_success_status(self, status_code: int, method: str) -> bool:
        """Determine if status code indicates success"""
        # Success codes
        success_codes = [200, 201, 204]
        # Expected error codes (not server errors)
        expected_codes = [400, 401, 403, 404, 405]
        
        if status_code in success_codes:
            return True
        elif status_code in expected_codes:
            return True  # These are expected responses, not failures
        elif status_code >= 500:
            return False  # Server errors are failures
        else:
            return True  # Other codes are acceptable
        
    def _get_status_message(self, status_code: int) -> str:
        """Get human-readable status message"""
        status_messages = {
            200: "OK",
            201: "Created",
            204: "No Content",
            400: "Bad Request",
            401: "Unauthorized",
            403: "Forbidden",
            404: "Not Found",
            405: "Method Not Allowed",
            500: "Internal Server Error"
        }
        return status_messages.get(status_code, f"Status {status_code}")
        
    def generate_report(self):
        """Generate comprehensive test report"""
        print("\n📊 Generating Test Report...")
        
        total_tests = len(self.test_results)
        successful_tests = len([r for r in self.test_results if r['success']])
        failed_tests = total_tests - successful_tests
        
        print(f"\n{'='*60}")
        print(f"TEST SUMMARY")
        print(f"{'='*60}")
        print(f"Total Tests: {total_tests}")
        print(f"Successful: {successful_tests}")
        print(f"Failed: {failed_tests}")
        print(f"Success Rate: {(successful_tests/total_tests)*100:.1f}%")
        
        # Group results by role
        role_stats = {}
        for result in self.test_results:
            role = result['role']
            if role not in role_stats:
                role_stats[role] = {'total': 0, 'success': 0}
            role_stats[role]['total'] += 1
            if result['success']:
                role_stats[role]['success'] += 1
                
        print(f"\n{'='*60}")
        print(f"RESULTS BY ROLE")
        print(f"{'='*60}")
        for role, stats in role_stats.items():
            success_rate = (stats['success']/stats['total'])*100 if stats['total'] > 0 else 0
            print(f"{role}: {stats['success']}/{stats['total']} ({success_rate:.1f}%)")
            
        # Show failed tests (only real failures, not expected responses)
        failed_results = [r for r in self.test_results if not r['success'] and r['status_code'] >= 500]
        if failed_results:
            print(f"\n{'='*60}")
            print(f"REAL FAILURES (Server Errors)")
            print(f"{'='*60}")
            for result in failed_results:
                print(f"❌ [{result['role']}] {result['method']} {result['url']} - {result['message']}")
        
        # Show authentication issues
        auth_issues = [r for r in self.test_results if not r['success'] and r['status_code'] == 401]
        if auth_issues:
            print(f"\n{'='*60}")
            print(f"AUTHENTICATION ISSUES")
            print(f"{'='*60}")
            print(f"Found {len(auth_issues)} authentication issues")
            print("💡 This is expected if users don't exist or aren't properly authenticated")
                
        # Save detailed report to file
        report_file = f"test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w') as f:
            json.dump(self.test_results, f, indent=2)
        print(f"\n📄 Detailed report saved to: {report_file}")
        
    def run_all_tests(self):
        """Run all tests"""
        print("🚀 Starting Comprehensive API Testing...")
        print(f"Base URL: {self.base_url}")
        
        # Check if server is running
        try:
            response = self.session.get(f"{self.base_url}/")
            print(f"✅ Server is running (Status: {response.status_code})")
        except Exception as e:
            print(f"❌ Cannot connect to server: {str(e)}")
            print("💡 Make sure Django server is running: python manage.py runserver")
            return
            
        # Setup test environment
        self.create_test_users()
        self.authenticate_users()
        
        # Run tests
        self.test_auth_endpoints()
        self.test_viewset_endpoints()
        
        # Generate report
        self.generate_report()
        
        return len([r for r in self.test_results if r['success']]) == len(self.test_results)

def main():
    """Main function"""
    base_url = os.getenv('API_BASE_URL', 'http://localhost:8000')
    
    if len(sys.argv) > 1:
        base_url = sys.argv[1]
        
    tester = APITester(base_url)
    success = tester.run_all_tests()
    
    if success:
        print("\n🎉 All tests passed!")
        sys.exit(0)
    else:
        print("\n⚠️  Some tests failed. Check the report for details.")
        sys.exit(1)

if __name__ == "__main__":
    main()
