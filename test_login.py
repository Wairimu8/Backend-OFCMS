import requests
import json

# Test data
test_credentials = {
    'username': 'admin',
    'password': 'admin'
}

# Make request to login endpoint
url = 'http://localhost:8000/api/accounts/login/'
headers = {
    'Content-Type': 'application/json',
}

print(f"Testing login endpoint: {url}")
print(f"Request data: {json.dumps(test_credentials, indent=2)}")
print(f"Headers: {json.dumps(dict(headers), indent=2)}")
print("\n" + "="*50 + "\n")

try:
    response = requests.post(url, json=test_credentials, headers=headers)
    print(f"Status Code: {response.status_code}")
    print(f"Response Headers: {dict(response.headers)}")
    print(f"Response Body:\n{json.dumps(response.json(), indent=2)}")
except Exception as e:
    print(f"Error: {e}")
