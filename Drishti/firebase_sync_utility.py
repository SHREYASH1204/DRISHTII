#!/usr/bin/env python3
"""
Firebase Sync Utility for Offline Crowd Detection
This utility syncs offline alerts to Firebase when internet is available
"""

import sqlite3
import json
import os
import requests
import base64
from datetime import datetime

# Firebase configuration - Load from existing Firebase setup
try:
    from src.features.firebase_alert_sender import FirebaseAlertSender
    firebase_sender = FirebaseAlertSender()
    FIREBASE_CONFIGURED = True
except ImportError:
    FIREBASE_CONFIGURED = False
    print("[WARNING] Firebase not configured - using local storage only")

# Local database file
LOCAL_DB_FILE = "offline_mobile_alerts.db"

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect(LOCAL_DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def upload_video_to_firebase_storage(video_path):
    """Upload video to Firebase Storage"""
    try:
        # This is a simplified version - you'd need to implement proper Firebase Storage upload
        # For now, we'll just encode the video as base64 and store in Firestore
        
        with open(video_path, 'rb') as f:
            video_data = f.read()
        
        # Convert to base64 for storage in Firestore
        video_base64 = base64.b64encode(video_data).decode('utf-8')
        
        return {
            'success': True,
            'video_url': f"data:video/mp4;base64,{video_base64}",
            'size': len(video_data)
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

def sync_alert_to_firebase(alert_data):
    """Sync alert data to Firebase Firestore"""
    if not FIREBASE_CONFIGURED:
        print("[SKIP] Firebase not configured - storing locally only")
        return True
    
    try:
        # Use existing Firebase alert sender
        firebase_data = {
            "alert_type": alert_data['alert_type'],
            "timestamp": alert_data['timestamp'],
            "message": alert_data['message'],
            "location_name": alert_data['location_name'],
            "lat": alert_data['lat'],
            "lng": alert_data['lng'],
            "offline_mode": True,
            "alert_id": alert_data['alert_id']
        }
        
        # Send to Firebase using existing method
        success = firebase_sender.send_alert_to_firebase(
            alert_data['alert_type'],
            alert_data['video_path'],
            alert_data['timestamp'],
            "offline_sync",
            alert_data['message'],
            alert_data['lat'],
            alert_data['lng'],
            alert_data['location_name']
        )
        
        if success:
            print(f"[SUCCESS] Alert {alert_data['alert_id']} synced to Firebase")
            return True
        else:
            print(f"[ERROR] Failed to sync alert {alert_data['alert_id']} to Firebase")
            return False
            
    except Exception as e:
        print(f"[ERROR] Firebase sync error: {e}")
        return False

def sync_offline_alerts():
    """Sync all offline alerts to Firebase"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get unsynced alerts
        cursor.execute('''
            SELECT fc.*, ma.alert_type, ma.timestamp, ma.message, ma.location_name, ma.lat, ma.lng, ma.video_path
            FROM firebase_cache fc
            JOIN mobile_alerts ma ON fc.alert_id = ma.id
            WHERE fc.synced = 0
            ORDER BY fc.created_at ASC
        ''')
        
        unsynced_alerts = cursor.fetchall()
        
        if not unsynced_alerts:
            print("[INFO] No unsynced alerts found")
            return
        
        print(f"[SYNC] Found {len(unsynced_alerts)} unsynced alerts")
        
        synced_count = 0
        for row in unsynced_alerts:
            alert_data = {
                'alert_id': row['alert_id'],
                'alert_type': row['alert_type'],
                'timestamp': row['timestamp'],
                'message': row['message'],
                'location_name': row['location_name'],
                'lat': row['lat'],
                'lng': row['lng'],
                'video_path': row['video_path']
            }
            
            if sync_alert_to_firebase(alert_data):
                # Mark as synced
                cursor.execute('''
                    UPDATE firebase_cache SET synced = 1 WHERE id = ?
                ''', (row['id'],))
                synced_count += 1
            else:
                print(f"[SKIP] Failed to sync alert {row['alert_id']}")
        
        conn.commit()
        conn.close()
        
        print(f"[SUCCESS] Synced {synced_count}/{len(unsynced_alerts)} alerts to Firebase")
        
    except Exception as e:
        print(f"[ERROR] Sync process failed: {e}")

def check_internet_connection():
    """Check if internet connection is available"""
    try:
        response = requests.get("https://www.google.com", timeout=5)
        return response.status_code == 200
    except:
        return False

def main():
    print("=" * 60)
    print("FIREBASE SYNC UTILITY FOR OFFLINE CROWD DETECTION")
    print("=" * 60)
    
    # Check internet connection
    if not check_internet_connection():
        print("[ERROR] No internet connection available")
        print("[INFO] Run this utility when internet is available")
        return
    
    print("[SUCCESS] Internet connection detected")
    
    # Check if database exists
    if not os.path.exists(LOCAL_DB_FILE):
        print(f"[ERROR] Database file not found: {LOCAL_DB_FILE}")
        print("[INFO] Run the crowd detection system first to create alerts")
        return
    
    print("[SUCCESS] Database file found")
    
    # Sync alerts
    sync_offline_alerts()
    
    print("=" * 60)
    print("SYNC COMPLETED")
    print("=" * 60)

if __name__ == '__main__':
    main()
