#!/usr/bin/env python3
"""
Test location detection for camera monitoring
"""

import sys
import os
sys.path.append('src/features')

def test_location_detection():
    """Test location detection functionality"""
    print("[LOCATION] Testing Location Detection")
    print("=" * 40)
    
    # Import the location functions
    from detect_density_alert import get_location_from_ip, get_current_location, setup_camera_location
    
    print("\n1. Testing IP-based location detection...")
    ip_location = get_location_from_ip()
    if ip_location:
        print(f"[SUCCESS] IP Location detected: {ip_location['name']}")
        print(f"   GPS: {ip_location['lat']}, {ip_location['lng']}")
    else:
        print("[ERROR] Could not detect location from IP")
    
    print("\n2. Testing saved location...")
    saved_location = get_current_location()
    print(f"[SAVED] Saved location: {saved_location['name']}")
    if saved_location.get('lat') and saved_location.get('lng'):
        print(f"   GPS: {saved_location['lat']}, {saved_location['lng']}")
    else:
        print("   No GPS coordinates saved")
    
    print("\n3. Testing camera location setup...")
    print("   (This would normally prompt for manual input)")
    print("   For testing, we'll skip the interactive setup")
    
    print("\n[SUCCESS] Location detection test completed!")
    print("\n[USAGE] Usage:")
    print("   - Live camera: python src/features/detect_density_alert.py --camera 0")
    print("   - Mobile IP: python src/features/detect_density_alert.py --camera http://192.168.1.100:8080/video")
    print("   - Video file: python src/features/detect_density_alert.py --video your_video.mp4")

if __name__ == "__main__":
    test_location_detection()
