#!/usr/bin/env python3
"""
Background Firebase Sync Service
Automatically syncs offline alerts to Firebase in the background
"""

import sqlite3
import json
import time
import threading
import os
from datetime import datetime

# Firebase integration
try:
    from src.features.firebase_alert_sender import FirebaseAlertSender
    firebase_sender = FirebaseAlertSender()
    FIREBASE_AVAILABLE = True
except ImportError:
    FIREBASE_AVAILABLE = False

# Local database file
LOCAL_DB_FILE = "offline_mobile_alerts.db"

class BackgroundSyncService:
    def __init__(self, sync_interval=30):
        self.sync_interval = sync_interval  # seconds
        self.running = False
        self.sync_thread = None
        
    def get_db_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(LOCAL_DB_FILE)
        conn.row_factory = sqlite3.Row
        return conn
    
    def check_internet_connection(self):
        """Check if internet connection is available"""
        try:
            import requests
            response = requests.get("https://www.google.com", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def sync_unsynced_alerts(self):
        """Sync all unsynced alerts to Firebase"""
        if not FIREBASE_AVAILABLE:
            return
        
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Get unsynced alerts
            cursor.execute('''
                SELECT fc.*, ma.alert_type, ma.timestamp, ma.message, ma.location_name, ma.lat, ma.lng, ma.video_path
                FROM firebase_cache fc
                JOIN mobile_alerts ma ON fc.alert_id = ma.id
                WHERE fc.synced = 0
                ORDER BY fc.created_at ASC
                LIMIT 5
            ''')
            
            unsynced_alerts = cursor.fetchall()
            
            if not unsynced_alerts:
                return
            
            print(f"[BACKGROUND SYNC] Found {len(unsynced_alerts)} unsynced alerts")
            
            synced_count = 0
            for row in unsynced_alerts:
                try:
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
                    
                    # Try to sync to Firebase
                    sync_success = firebase_sender.send_alert_to_firebase(
                        alert_data['alert_type'],
                        alert_data['video_path'],
                        alert_data['timestamp'],
                        "background_sync",
                        alert_data['message'],
                        alert_data['lat'],
                        alert_data['lng'],
                        alert_data['location_name']
                    )
                    
                    if sync_success:
                        # Mark as synced
                        cursor.execute('''
                            UPDATE firebase_cache SET synced = 1 WHERE id = ?
                        ''', (row['id'],))
                        synced_count += 1
                        print(f"[BACKGROUND SYNC] Alert {alert_data['alert_id']} synced successfully")
                    else:
                        print(f"[BACKGROUND SYNC] Failed to sync alert {alert_data['alert_id']}")
                        
                except Exception as e:
                    print(f"[BACKGROUND SYNC] Error syncing alert {row['alert_id']}: {e}")
            
            conn.commit()
            conn.close()
            
            if synced_count > 0:
                print(f"[BACKGROUND SYNC] Successfully synced {synced_count} alerts")
                
        except Exception as e:
            print(f"[BACKGROUND SYNC] Error in sync process: {e}")
    
    def sync_loop(self):
        """Main sync loop running in background"""
        while self.running:
            try:
                if self.check_internet_connection():
                    self.sync_unsynced_alerts()
                else:
                    print("[BACKGROUND SYNC] No internet connection - skipping sync")
                
                # Wait before next sync attempt
                time.sleep(self.sync_interval)
                
            except Exception as e:
                print(f"[BACKGROUND SYNC] Error in sync loop: {e}")
                time.sleep(self.sync_interval)
    
    def start(self):
        """Start the background sync service"""
        if not FIREBASE_AVAILABLE:
            print("[BACKGROUND SYNC] Firebase not available - sync service disabled")
            return
        
        if self.running:
            print("[BACKGROUND SYNC] Service already running")
            return
        
        self.running = True
        self.sync_thread = threading.Thread(target=self.sync_loop, daemon=True)
        self.sync_thread.start()
        print(f"[BACKGROUND SYNC] Service started (sync every {self.sync_interval}s)")
    
    def stop(self):
        """Stop the background sync service"""
        if not self.running:
            return
        
        self.running = False
        if self.sync_thread:
            self.sync_thread.join(timeout=5)
        print("[BACKGROUND SYNC] Service stopped")
    
    def force_sync(self):
        """Force immediate sync of all unsynced alerts"""
        if not FIREBASE_AVAILABLE:
            print("[BACKGROUND SYNC] Firebase not available")
            return
        
        print("[BACKGROUND SYNC] Force sync requested")
        self.sync_unsynced_alerts()

# Global sync service instance
sync_service = BackgroundSyncService(sync_interval=30)

def start_background_sync():
    """Start the background sync service"""
    sync_service.start()

def stop_background_sync():
    """Stop the background sync service"""
    sync_service.stop()

def force_sync():
    """Force immediate sync"""
    sync_service.force_sync()

if __name__ == "__main__":
    print("=" * 60)
    print("BACKGROUND FIREBASE SYNC SERVICE")
    print("=" * 60)
    
    if not FIREBASE_AVAILABLE:
        print("[ERROR] Firebase not configured")
        exit(1)
    
    print("[INFO] Starting background sync service...")
    print("[INFO] Press Ctrl+C to stop")
    
    try:
        sync_service.start()
        
        # Keep the service running
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n[INFO] Stopping background sync service...")
        sync_service.stop()
        print("[INFO] Service stopped")




