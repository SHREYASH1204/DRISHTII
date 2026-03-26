#!/usr/bin/env python3
"""
Test script to verify email and Firebase functionality
"""

import os
import sys
sys.path.append('src/features')

from firebase_alert_sender import firebase_sender
import datetime

def test_email():
    """Test email functionality"""
    print("Testing email functionality...")
    
    # Import the email function
    from detect_density_alert import send_alert_email
    
    # Create a test video file (empty)
    test_video = "test_alert.mp4"
    with open(test_video, 'w') as f:
        f.write("test")
    
    try:
        send_alert_email(test_video, "TEST EMAIL - This is a test alert from the crowd monitoring system.", "TEST")
        print("[SUCCESS] Email test completed - check your inbox!")
    except Exception as e:
        print(f"[ERROR] Email test failed: {e}")
    finally:
        # Clean up test file
        if os.path.exists(test_video):
            os.remove(test_video)

def test_firebase():
    """Test Firebase functionality"""
    print("Testing Firebase functionality...")
    
    try:
        # Create a test video file
        test_video = "test_firebase_alert.mp4"
        with open(test_video, 'w') as f:
            f.write("test")
        
        # Send test alert to Firebase
        result = firebase_sender.send_alert_to_firebase(
            alert_type="TEST",
            video_path=test_video,
            timestamp=datetime.datetime.now().timestamp(),
            video_source="test_camera",
            message="TEST ALERT - This is a test from the crowd monitoring system"
        )
        
        if result:
            print("✅ Firebase test completed - check your Flutter app!")
        else:
            print("❌ Firebase test failed")
            
    except Exception as e:
        print(f"❌ Firebase test failed: {e}")
    finally:
        # Clean up test file
        if os.path.exists(test_video):
            os.remove(test_video)

if __name__ == "__main__":
    print("[TEST] Testing Alert System")
    print("=" * 30)
    
    print("\n1. Testing Email...")
    test_email()
    
    print("\n2. Testing Firebase...")
    test_firebase()
    
    print("\n✅ Test completed!")
    print("Check your email inbox and Flutter app for test alerts.")
