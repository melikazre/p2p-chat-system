#!/usr/bin/env python3
"""
Integration tests for the STUN discovery server.
"""

import requests
import json
import time
import sys

STUN_SERVER = "http://localhost:8000"

def print_section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")

def test_health_check():
    """Test STUN server health check"""
    print_section("1. Testing Health Check")
    try:
        response = requests.get(f"{STUN_SERVER}/health")
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        assert response.status_code == 200, "Health check failed"
        print("✅ Health check passed")
        return True
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return False

def test_register_peer():
    """Test peer registration"""
    print_section("2. Testing Peer Registration")
    
    peers = [
        {"username": "alice", "ip": "192.168.1.100", "port": 5001},
        {"username": "bob", "ip": "192.168.1.101", "port": 5002},
        {"username": "charlie", "ip": "192.168.1.102", "port": 5003}
    ]
    
    for peer in peers:
        try:
            response = requests.post(
                f"{STUN_SERVER}/register",
                json=peer
            )
            print(f"Registering {peer['username']}...")
            print(f"  Status Code: {response.status_code}")
            print(f"  Response: {response.json()}")
            assert response.status_code in [200, 201], f"Failed to register {peer['username']}"
            print(f"  ✅ {peer['username']} registered successfully")
        except Exception as e:
            print(f"  ❌ Failed to register {peer['username']}: {e}")
            return False
    
    print("\n✅ All peers registered successfully")
    return True

def test_get_all_peers():
    """Test getting all peers"""
    print_section("3. Testing Get All Peers")
    try:
        response = requests.get(f"{STUN_SERVER}/peers")
        print(f"Status Code: {response.status_code}")
        data = response.json()
        print(f"Response: {json.dumps(data, indent=2)}")
        assert response.status_code == 200, "Failed to get peers"
        assert 'peers' in data, "No peers key in response"
        assert len(data['peers']) >= 3, "Expected at least 3 peers"
        print(f"✅ Found {len(data['peers'])} peers")
        return True
    except Exception as e:
        print(f"❌ Failed to get peers: {e}")
        return False

def test_get_peer_info():
    """Test getting specific peer info"""
    print_section("4. Testing Get Peer Info")
    
    usernames = ["alice", "bob", "charlie"]
    
    for username in usernames:
        try:
            response = requests.get(
                f"{STUN_SERVER}/peerinfo",
                params={"username": username}
            )
            print(f"Getting info for {username}...")
            print(f"  Status Code: {response.status_code}")
            print(f"  Response: {json.dumps(response.json(), indent=2)}")
            assert response.status_code == 200, f"Failed to get info for {username}"
            print(f"  ✅ {username} info retrieved successfully")
        except Exception as e:
            print(f"  ❌ Failed to get info for {username}: {e}")
            return False
    
    print("\n✅ All peer info retrieved successfully")
    return True

def test_get_nonexistent_peer():
    """Test getting info for non-existent peer"""
    print_section("5. Testing Non-existent Peer")
    try:
        response = requests.get(
            f"{STUN_SERVER}/peerinfo",
            params={"username": "nonexistent"}
        )
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.json()}")
        assert response.status_code == 404, "Expected 404 for non-existent peer"
        print("✅ Correctly returned 404 for non-existent peer")
        return True
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

def test_invalid_registration():
    """Test registration with invalid data"""
    print_section("6. Testing Invalid Registration")
    
    invalid_data = [
        {},  # Empty data
        {"username": "test"},  # Missing ip and port
        {"username": "test", "ip": "192.168.1.1"},  # Missing port
        {"username": "test", "ip": "192.168.1.1", "port": "invalid"}  # Invalid port
    ]
    
    for i, data in enumerate(invalid_data, 1):
        try:
            response = requests.post(
                f"{STUN_SERVER}/register",
                json=data
            )
            print(f"Test {i}: {data}")
            print(f"  Status Code: {response.status_code}")
            assert response.status_code == 400, "Expected 400 for invalid data"
            print(f"  ✅ Correctly rejected invalid data")
        except Exception as e:
            print(f"  ❌ Test failed: {e}")
            return False
    
    print("\n✅ All invalid registration tests passed")
    return True

def test_unregister_peer():
    """Test peer unregistration"""
    print_section("7. Testing Peer Unregistration")
    try:
        response = requests.post(
            f"{STUN_SERVER}/unregister",
            json={"username": "charlie"}
        )
        print(f"Unregistering charlie...")
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.json()}")
        assert response.status_code == 200, "Failed to unregister peer"
        
        # Verify peer is removed
        response = requests.get(f"{STUN_SERVER}/peers")
        peers = response.json()['peers']
        usernames = [p['username'] for p in peers]
        assert 'charlie' not in usernames, "Peer still exists after unregistration"
        
        print("✅ Peer unregistered successfully")
        return True
    except Exception as e:
        print(f"❌ Unregistration test failed: {e}")
        return False

def run_all_tests():
    """Run all tests"""
    print("\n" + "="*60)
    print("  P2P CHAT SYSTEM - AUTOMATED TESTS")
    print("="*60)
    
    tests = [
        ("Health Check", test_health_check),
        ("Peer Registration", test_register_peer),
        ("Get All Peers", test_get_all_peers),
        ("Get Peer Info", test_get_peer_info),
        ("Non-existent Peer", test_get_nonexistent_peer),
        ("Invalid Registration", test_invalid_registration),
        ("Peer Unregistration", test_unregister_peer)
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
            time.sleep(0.5)  # Small delay between tests
        except Exception as e:
            print(f"❌ Test '{name}' crashed: {e}")
            results.append((name, False))
    
    # Print summary
    print_section("TEST SUMMARY")
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{status}: {name}")
    
    print(f"\n{'='*60}")
    print(f"  Results: {passed}/{total} tests passed")
    print(f"{'='*60}\n")
    
    return passed == total

if __name__ == '__main__':
    print("Starting tests in 2 seconds...")
    print("Make sure STUN server is running on http://localhost:8000")
    time.sleep(2)
    
    try:
        success = run_all_tests()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nTests failed with error: {e}")
        sys.exit(1)
