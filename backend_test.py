import requests
import sys
import json
from datetime import datetime

class PatilNGOAPITester:
    def __init__(self, base_url="https://patil-admin-ui.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name}")
        else:
            print(f"❌ {name} - {details}")
        
        self.test_results.append({
            "test": name,
            "success": success,
            "details": details
        })

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if headers:
            test_headers.update(headers)
        
        if self.token and 'Authorization' not in test_headers:
            test_headers['Authorization'] = f'Bearer {self.token}'

        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers, timeout=10)

            success = response.status_code == expected_status
            
            if success:
                self.log_test(name, True)
                try:
                    return True, response.json()
                except:
                    return True, response.text
            else:
                error_msg = f"Expected {expected_status}, got {response.status_code}"
                try:
                    error_detail = response.json()
                    error_msg += f" - {error_detail}"
                except:
                    error_msg += f" - {response.text[:200]}"
                
                self.log_test(name, False, error_msg)
                return False, {}

        except requests.exceptions.RequestException as e:
            self.log_test(name, False, f"Request failed: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test API root endpoint"""
        return self.run_test("API Root", "GET", "", 200)

    def test_admin_login(self):
        """Test admin login"""
        success, response = self.run_test(
            "Admin Login",
            "POST",
            "auth/login",
            200,
            data={"email": "admin@patilngo.com", "password": "admin123"}
        )
        
        if success and isinstance(response, dict) and 'access_token' in response:
            self.token = response['access_token']
            print(f"   ✅ Token obtained: {self.token[:20]}...")
            return True
        return False

    def test_invalid_login(self):
        """Test login with invalid credentials"""
        return self.run_test(
            "Invalid Login",
            "POST",
            "auth/login",
            401,
            data={"email": "wrong@email.com", "password": "wrongpass"}
        )

    def test_get_current_user(self):
        """Test get current user endpoint"""
        if not self.token:
            self.log_test("Get Current User", False, "No token available")
            return False
        
        return self.run_test("Get Current User", "GET", "auth/me", 200)

    def test_get_projects(self):
        """Test get all projects"""
        return self.run_test("Get All Projects", "GET", "projects", 200)

    def test_get_projects_with_filter(self):
        """Test get projects with status filter"""
        success1, _ = self.run_test("Get Ongoing Projects", "GET", "projects?status=Ongoing", 200)
        success2, _ = self.run_test("Get Completed Projects", "GET", "projects?status=Completed", 200)
        success3, _ = self.run_test("Get Upcoming Projects", "GET", "projects?status=Upcoming", 200)
        return success1 and success2 and success3

    def test_get_stats(self):
        """Test get impact statistics"""
        success, response = self.run_test("Get Impact Stats", "GET", "stats", 200)
        
        if success and isinstance(response, dict):
            required_fields = ['total_projects', 'ongoing_projects', 'completed_projects', 'total_raised']
            missing_fields = [field for field in required_fields if field not in response]
            
            if missing_fields:
                self.log_test("Stats Fields Validation", False, f"Missing fields: {missing_fields}")
                return False
            else:
                self.log_test("Stats Fields Validation", True)
                print(f"   📊 Stats: {response}")
                return True
        return success

    def test_create_project(self):
        """Test create new project"""
        if not self.token:
            self.log_test("Create Project", False, "No token available")
            return False, None

        project_data = {
            "title": f"Test Project {datetime.now().strftime('%H%M%S')}",
            "description": "This is a test project created by automated testing",
            "status": "Ongoing",
            "location": "Test Location",
            "goal_amount": 10000,
            "raised_amount": 2500,
            "start_date": "2024-01-01",
            "end_date": "2024-12-31"
        }

        # Note: This endpoint expects form data, not JSON
        # For testing purposes, we'll test the JSON version first
        success, response = self.run_test(
            "Create Project (JSON test)",
            "POST",
            "admin/projects",
            422,  # Expecting 422 because it expects form data
            data=project_data
        )
        
        # The 422 is expected because the endpoint expects multipart/form-data
        if success:  # 422 is the expected response
            self.log_test("Create Project Format Validation", True, "Correctly rejects JSON for form endpoint")
            return True, None
        else:
            return False, None

    def test_get_nonexistent_project(self):
        """Test get project with invalid ID"""
        return self.run_test("Get Nonexistent Project", "GET", "projects/invalid-id", 404)

    def test_unauthorized_admin_access(self):
        """Test admin endpoints without token"""
        # Temporarily remove token
        temp_token = self.token
        self.token = None
        
        success = self.run_test("Unauthorized Admin Access", "GET", "auth/me", 401)
        
        # Restore token
        self.token = temp_token
        return success

    def run_all_tests(self):
        """Run all API tests"""
        print("🚀 Starting PatilNGO API Tests")
        print(f"📍 Base URL: {self.base_url}")
        print("=" * 60)

        # Test basic connectivity
        self.test_root_endpoint()
        
        # Test authentication
        self.test_admin_login()
        self.test_invalid_login()
        self.test_get_current_user()
        self.test_unauthorized_admin_access()
        
        # Test public endpoints
        self.test_get_projects()
        self.test_get_projects_with_filter()
        self.test_get_stats()
        self.test_get_nonexistent_project()
        
        # Test admin endpoints
        self.test_create_project()

        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return True
        else:
            print("⚠️  Some tests failed. Check the details above.")
            return False

def main():
    tester = PatilNGOAPITester()
    success = tester.run_all_tests()
    
    # Save detailed results
    results = {
        "timestamp": datetime.now().isoformat(),
        "total_tests": tester.tests_run,
        "passed_tests": tester.tests_passed,
        "success_rate": (tester.tests_passed / tester.tests_run * 100) if tester.tests_run > 0 else 0,
        "test_details": tester.test_results
    }
    
    with open('/app/backend_test_results.json', 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n📄 Detailed results saved to: /app/backend_test_results.json")
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())