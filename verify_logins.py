import requests
import json

# Test different users
test_users = [
    ('Cynthia', 'cynthia123'),
    ('Liz', 'liz123'),
]

print("Testing login for multiple users...\n")

for username, password in test_users:
    credentials = {
        'username': username,
        'password': password
    }
    
    url = 'http://localhost:8000/api/accounts/login/'
    
    try:
        response = requests.post(url, json=credentials)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ {username} login SUCCESS")
            print(f"  Token: {data['token'][:20]}...")
            print(f"  Role: {data['user']['profile']['role']}")
        else:
            print(f"✗ {username} login FAILED - Status {response.status_code}")
            print(f"  Error: {response.json()}")
        print()
    except Exception as e:
        print(f"✗ Error testing {username}: {e}\n")
